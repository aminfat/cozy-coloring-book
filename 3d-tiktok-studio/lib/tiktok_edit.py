#!/usr/bin/env python3
"""tiktok_edit - automated editing & TikTok export with FFmpeg (no Blender needed).

  encode  FRAMES_DIR OUT.mp4 [--fps 30] [--slowmo 2] [--interp] [--loop none|pingpong|repeat:N]
  concat  OUT.mp4 CLIP1 CLIP2 ... [--xfade 0.4] [--transition fade|slideup|circleopen|...]
  audio   IN.mp4 AUDIO OUT.mp4 [--volume 1.0]           (trims to video, fades out)
  text    IN.mp4 OUT.mp4 --text "..." [--y 0.12] [--size 72] [--start 0] [--end 3]
  speed   IN.mp4 OUT.mp4 --factor 0.5 [--interp]       (0.5 = slow motion x2)
  probe   FILE.mp4                                      (checks 1080x1920 / H.264 / fps)
  thumb   IN.mp4 OUT.jpg [--t 1.0]
  sheet   IN.mp4 OUT.jpg [--n 12]                        (contact sheet for visual QA)
All outputs: H.264 High, yuv420p, 1080x1920, CRF 17, +faststart (TikTok/Reels/Shorts ready).
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

W, H = 1080, 1920
FONT = os.path.join(os.environ.get("STUDIO_HOME", os.path.expanduser("~/3d-studio")), "assets", "font.ttf")
X264 = ["-c:v", "libx264", "-preset", "slow", "-crf", "17", "-profile:v", "high", "-level", "4.2",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart"]


def run(cmd):
    print("$", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True)


def fit_916(extra=""):
    """Scale/crop any input to exactly 1080x1920."""
    f = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1"
    return f + ("," + extra if extra else "")


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=codec_name,profile,width,height,r_frame_rate,pix_fmt,nb_frames:format=duration,size",
                          "-of", "json", path], capture_output=True, text=True, check=True).stdout
    d = json.loads(out)
    s, f = d["streams"][0], d["format"]
    num, den = map(int, s["r_frame_rate"].split("/"))
    info = {"file": path, "codec": s["codec_name"], "profile": s.get("profile"), "width": s["width"],
            "height": s["height"], "fps": round(num / den, 3), "pix_fmt": s["pix_fmt"],
            "frames": int(s.get("nb_frames", 0) or 0), "duration_s": round(float(f["duration"]), 3),
            "size_mb": round(int(f["size"]) / 1e6, 2)}
    info["tiktok_ok"] = (info["codec"] == "h264" and info["width"] == W and info["height"] == H
                         and info["pix_fmt"] == "yuv420p" and info["fps"] in (24, 25, 30, 50, 60))
    return info


def encode(frames_dir, out, fps=30, slowmo=1.0, interp=False, loop="none", pattern="frame_%05d.png"):
    first = sorted(f for f in os.listdir(frames_dir) if f.endswith(".png"))
    if not first:
        sys.exit(f"no PNG frames in {frames_dir}")
    start = int(first[0].split("_")[-1].split(".")[0])
    vf = [fit_916()]
    if slowmo and slowmo != 1:
        vf.append(f"setpts={slowmo}*PTS")
        if interp:
            vf.append(f"minterpolate=fps={fps}:mi_mode=mci:mc_mode=aobmc:vsbmc=1")
        else:
            vf.append(f"fps={fps}")
    src_fps = fps
    tmp = out + ".tmp.mp4" if loop != "none" else out
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-framerate", str(src_fps),
         "-start_number", str(start), "-i", os.path.join(frames_dir, pattern), "-vf", ",".join(vf),
         "-r", str(fps), *X264, tmp])
    if loop.startswith("pingpong"):
        run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", tmp, "-filter_complex",
             "[0:v]split[a][b];[b]reverse[r];[a][r]concat=n=2:v=1[v]", "-map", "[v]", *X264, out])
        os.remove(tmp)
    elif loop.startswith("repeat"):
        n = int(loop.split(":")[1]) if ":" in loop else 2
        run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-stream_loop", str(n - 1), "-i", tmp,
             "-c", "copy", "-movflags", "+faststart", out])
        os.remove(tmp)
    return probe(out)


def concat(out, clips, xfade=0.4, transition="fade", fps=30):
    if len(clips) == 1:
        shutil.copy(clips[0], out)
        return probe(out)
    durs = [probe(c)["duration_s"] for c in clips]
    inputs = sum((["-i", c] for c in clips), [])
    parts = [f"[{i}:v]{fit_916()},fps={fps},format=yuv420p[v{i}]" for i in range(len(clips))]
    prev, off = "v0", 0.0
    for i in range(1, len(clips)):
        off += durs[i - 1] - xfade
        lab = f"x{i}"
        parts.append(f"[{prev}][v{i}]xfade=transition={transition}:duration={xfade}:offset={off:.3f}[{lab}]")
        prev = lab
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *inputs, "-filter_complex", ";".join(parts),
         "-map", f"[{prev}]", *X264, out])
    return probe(out)


def add_audio(inp, audio, out, volume=1.0):
    d = probe(inp)["duration_s"]
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", inp, "-i", audio, "-filter_complex",
         f"[1:a]volume={volume},afade=t=out:st={max(0, d - 0.6):.2f}:d=0.6,atrim=0:{d:.3f}[a]",
         "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
         "-movflags", "+faststart", out])
    return probe(out)


def text(inp, out, txt, y=0.12, size=72, start=0.0, end=None, color="white"):
    font_opt = f"fontfile='{FONT}'" if os.path.exists(FONT) else "font='Sans'"
    esc = txt.replace("\\", "\\\\").replace(":", "\\:").replace("'", "’")
    en = f":enable='between(t,{start},{end})'" if end else ""
    vf = (f"drawtext={font_opt}:text='{esc}':fontsize={size}:fontcolor={color}:x=(w-text_w)/2:"
          f"y=h*{y}:borderw=4:bordercolor=black@0.55{en}")
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", inp, "-vf", vf, *X264, "-c:a", "copy", out])
    return probe(out)


def speed(inp, out, factor=0.5, interp=False, fps=None):
    fps = fps or probe(inp)["fps"]
    vf = f"setpts={1 / factor}*PTS"
    vf += f",minterpolate=fps={fps}:mi_mode=mci:mc_mode=aobmc:vsbmc=1" if interp else f",fps={fps}"
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", inp, "-vf", vf, "-an", *X264, out])
    return probe(out)


def thumb(inp, out, t=1.0):
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", str(t), "-i", inp, "-frames:v", "1",
         "-q:v", "2", out])
    return out


def sheet(inp, out, n=12):
    d = probe(inp)
    every = max(1, d["frames"] // n) if d["frames"] else 10
    cols = 6 if n > 6 else n
    rows = -(-n // cols)
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", inp, "-vf",
         f"select='not(mod(n\\,{every}))',scale=270:480,tile={cols}x{rows}", "-frames:v", "1", "-q:v", "3", out])
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    e = sp.add_parser("encode"); e.add_argument("frames"); e.add_argument("out")
    e.add_argument("--fps", type=int, default=30); e.add_argument("--slowmo", type=float, default=1.0)
    e.add_argument("--interp", action="store_true"); e.add_argument("--loop", default="none")
    c = sp.add_parser("concat"); c.add_argument("out"); c.add_argument("clips", nargs="+")
    c.add_argument("--xfade", type=float, default=0.4); c.add_argument("--transition", default="fade")
    c.add_argument("--fps", type=int, default=30)
    a = sp.add_parser("audio"); a.add_argument("inp"); a.add_argument("audio"); a.add_argument("out")
    a.add_argument("--volume", type=float, default=1.0)
    t = sp.add_parser("text"); t.add_argument("inp"); t.add_argument("out"); t.add_argument("--text", required=True)
    t.add_argument("--y", type=float, default=0.12); t.add_argument("--size", type=int, default=72)
    t.add_argument("--start", type=float, default=0); t.add_argument("--end", type=float)
    s = sp.add_parser("speed"); s.add_argument("inp"); s.add_argument("out")
    s.add_argument("--factor", type=float, default=0.5); s.add_argument("--interp", action="store_true")
    p = sp.add_parser("probe"); p.add_argument("file")
    th = sp.add_parser("thumb"); th.add_argument("inp"); th.add_argument("out"); th.add_argument("--t", type=float, default=1.0)
    sh = sp.add_parser("sheet"); sh.add_argument("inp"); sh.add_argument("out"); sh.add_argument("--n", type=int, default=12)
    g = ap.parse_args()
    r = {"encode": lambda: encode(g.frames, g.out, g.fps, g.slowmo, g.interp, g.loop),
         "concat": lambda: concat(g.out, g.clips, g.xfade, g.transition, g.fps),
         "audio": lambda: add_audio(g.inp, g.audio, g.out, g.volume),
         "text": lambda: text(g.inp, g.out, g.text, g.y, g.size, g.start, g.end),
         "speed": lambda: speed(g.inp, g.out, g.factor, g.interp),
         "probe": lambda: probe(g.file),
         "thumb": lambda: thumb(g.inp, g.out, g.t),
         "sheet": lambda: sheet(g.inp, g.out, g.n)}[g.cmd]()
    print(json.dumps(r, indent=2) if isinstance(r, dict) else r)


if __name__ == "__main__":
    main()
