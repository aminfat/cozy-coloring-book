"""Variable-series engine - the "0% → 25% → 50% → 75% → 100% ???" TikTok format.

The same set is replayed once per variant with ONE parameter escalating; a big label names the variant;
the last variant is the extreme payoff (red label). Hard cuts, ~4 s per segment, fixed 3/4 camera.

  studio run lib/series.py -- --concept series/gravity.py [--out DIR] [--quality preview] [--pct 55]
                              [--only 0,4] [--sim-only] [--stills 1] [--seg 4.0]

A concept file defines:
  TITLE = "Gravité"                     # used for captions
  VARIANTS = [{"label": "LUNE", ...}, ..., {"label": "SOLEIL ???", "payoff": True, ...}]
  def build(v, seconds, fps): ...       # builds the whole scene with studio_lib, returns {"hero": obj}
  CAPTION = "..." ; HASHTAGS = "..."    # optional, for the posting note
"""
import json
import math
import os
import runpy
import shutil
import subprocess
import sys
import time
import wave

import bpy

import studio_lib as S

LIB = os.path.dirname(os.path.abspath(__file__))
EDIT = os.path.join(LIB, "tiktok_edit.py")
FONTS = ["/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
         os.path.join(S.STUDIO_HOME, "assets", "font.ttf")]
FONT = next((f for f in FONTS if os.path.exists(f)), None)


def sh(cmd):
    subprocess.run(cmd, check=True)


def impacts(hero, fps, start, end):
    """Frames where the hero's vertical motion is suddenly stopped (contacts) + strength 0..1."""
    sc, zs = bpy.context.scene, []
    for f in range(start, end + 1):
        sc.frame_set(f)
        ev = hero.evaluated_get(bpy.context.evaluated_depsgraph_get())
        if ev.type == "MESH" and len(ev.data.vertices):
            vs = ev.data.vertices
            co = [ev.matrix_world @ vs[j].co for j in range(0, len(vs), 7)]
            zs.append(sum(c.z for c in co) / len(co))
        else:
            zs.append(ev.matrix_world.translation.z)
    out, last = [], -99
    for i in range(4, len(zs) - 2):
        v_prev = (zs[i - 1] - zs[i - 4]) / 3 * fps      # windowed velocities: contacts span frames
        v_now = (zs[i + 2] - zs[i - 1]) / 3 * fps
        dv = v_now - v_prev
        if v_prev < -0.8 and dv > 1.2 and i - last > 8:
            out.append((i - 1, round(min(1.0, dv / 8.0), 2)))
            last = i
    sc.frame_set(start)
    return out


def synth_sfx(path, seconds, hits, fps, sr=44100, seed=1):
    """Soft 'thud + squish' per impact, synthesised (no copyrighted audio)."""
    import numpy as np
    rng = np.random.default_rng(seed)
    n = int(seconds * sr)
    buf = np.zeros(n)
    for frame, strength in hits:
        t0 = int(frame / fps * sr)
        L = int(0.45 * sr)
        t = np.arange(L) / sr
        thud = np.sin(2 * math.pi * (55 + 45 * np.exp(-t * 18)) * t) * np.exp(-t * 11)
        noise = rng.standard_normal(L)
        k = np.ones(40) / 40
        squish = np.convolve(noise, k, mode="same") * np.exp(-t * 16) * 0.8
        s = (thud * 0.9 + squish * 0.5) * (0.35 + 0.65 * strength)
        e = min(n, t0 + L)
        buf[t0:e] += s[: e - t0]
    peak = max(1e-6, float(np.abs(buf).max()))
    buf = np.clip(buf / peak * 0.7, -1, 1) if peak > 0.7 else buf
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((buf * 32767).astype("<i2").tobytes())


def label_filter(text, payoff):
    esc = text.replace("\\", "\\\\").replace(":", "\\:").replace("'", "’")
    color = "0xff2a2a" if payoff else "white"
    font = f"fontfile='{FONT}':" if FONT else ""
    return (f"drawtext={font}expansion=none:text='{esc}':fontsize=104:fontcolor={color}:x=(w-text_w)/2:y=h*0.105:"
            f"shadowcolor=black@0.45:shadowx=0:shadowy=6:borderw=2:bordercolor=black@0.25")


def label_clip(raw, sfx, clip, v):
    """Burn the big variable label + mux SFX. ffmpeg drawtext errors are fatal here (no silent unlabeled clip)."""
    r = subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", raw, "-i", sfx,
                        "-vf", label_filter(v["label"], v.get("payoff")), "-c:v", "libx264", "-preset", "slow",
                        "-crf", "17", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", clip],
                       capture_output=True, text=True)
    if r.returncode or r.stderr.strip():
        raise RuntimeError(f"label failed for {v['label']!r}: {r.stderr.strip()[:400]}")


def main():
    a = S.args(seconds=4.0, fps=30, quality="preview", concept="", only="", seg=0.0, reedit=0)   # --stills any = impact stills
    concept = runpy.run_path(os.path.abspath(a.concept))
    name = os.path.splitext(os.path.basename(a.concept))[0]
    out = os.path.abspath(a.out or os.path.join(S.STUDIO_HOME, "renders", "series", name))
    os.makedirs(out, exist_ok=True)
    seg_s = a.seg or concept.get("SEGMENT_SECONDS", a.seconds)
    variants = concept["VARIANTS"]
    idx = [int(i) for i in a.only.split(",")] if a.only else range(len(variants))
    report, t0 = {}, time.time()
    for i in idx:
        v = variants[i]
        S.log(f"=== variant {i}: {v['label']}")
        seg_dir = os.path.join(out, f"seg{i}")
        raw, sfx, clip = (os.path.join(seg_dir, n) for n in ("raw.mp4", "sfx.wav", "clip.mp4"))
        if a.reedit and os.path.exists(raw) and os.path.exists(sfx):   # re-label/re-cut without re-rendering
            label_clip(raw, sfx, clip, v)
            continue
        objs = concept["build"](v, seg_s, a.fps)
        sim = S.bake_physics(verbose=False)
        hero = objs["hero"]
        hits = impacts(hero, a.fps, 1, bpy.context.scene.frame_end)
        track = S.track(hero, step=6)
        report[i] = {"label": v["label"], "sim_s": round(sim, 1), "hits": hits, "track": track}
        S.log(f"variant {i} hits={hits} track={track}")
        os.makedirs(seg_dir, exist_ok=True)
        if a.sim_only:
            continue
        S.render_quality(a.quality)
        bpy.context.scene.render.resolution_percentage = a.pct or 55
        if a.stills:
            f = max(1, hits[0][0] if hits else bpy.context.scene.frame_end // 2)
            S.render_still(os.path.join(out, f"still_{i}_{f:03d}.png"), f)
            continue
        S.render_frames(os.path.join(seg_dir, "frames"))
        sh(["python3", EDIT, "encode", os.path.join(seg_dir, "frames"), raw, "--fps", str(a.fps)])
        synth_sfx(sfx, seg_s, hits, a.fps, seed=i + 1)
        label_clip(raw, sfx, clip, v)
    if a.reedit and not report:
        report = json.load(open(os.path.join(out, "report.json")))
    json.dump(report, open(os.path.join(out, "report.json"), "w"), indent=1, default=str)
    if a.sim_only or a.stills or a.only:
        S.log(f"done ({time.time() - t0:.0f}s) - partial run, no final edit")
        return
    # hard-cut montage of all segments, exact TikTok spec
    lst = os.path.join(out, "concat.txt")
    with open(lst, "w") as f:
        for i in idx:
            f.write(f"file '{os.path.join(out, f'seg{i}', 'clip.mp4')}'\n")
    final = os.path.join(out, f"{name}_tiktok_1080x1920.mp4")
    sh(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst,
        "-vf", "scale=1080:1920:flags=lanczos,setsar=1", "-c:v", "libx264", "-preset", "slow", "-crf", "17",
        "-profile:v", "high", "-level", "4.2", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart", final])
    info = json.loads(subprocess.run(["python3", EDIT, "probe", final], capture_output=True, text=True,
                                     check=True).stdout)
    sh(["python3", EDIT, "sheet", final, os.path.join(out, "sheet.jpg"), "--n", "18"])
    sh(["python3", EDIT, "thumb", final, os.path.join(out, "cover.jpg"), "--t",
        str(round(seg_s * (len(variants) - 1) + 1.2, 2))])
    with open(os.path.join(out, "post.txt"), "w") as f:
        f.write(concept.get("CAPTION", concept.get("TITLE", name)) + "\n\n" + concept.get("HASHTAGS", "") + "\n")
    S.report(final=final, video=info, minutes=round((time.time() - t0) / 60, 1))


main()
