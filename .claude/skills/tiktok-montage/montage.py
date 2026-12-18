#!/usr/bin/env python3
"""Rend un montage TikTok depuis un edit.json (voir edit.example.json). Usage: montage.py edit.json out.mp4"""
import json, os, subprocess, sys, tempfile

GRADES = {
    "china2": "eq=contrast=1.16:saturation=1.55:brightness=-0.05:gamma=0.93,curves=all='0/0.02 0.25/0.19 0.5/0.48 0.8/0.84 1/0.97',colorbalance=rs=-0.06:bs=0.10:rm=0.02:bm=0.03:rh=0.06:gh=0.01:bh=-0.05,vignette=PI/4.2",
    "china": "eq=contrast=1.18:saturation=1.45:brightness=-0.06:gamma=0.95,curves=all='0/0 0.2/0.14 0.5/0.46 0.8/0.82 1/0.96':b='0/0.03 0.5/0.5 1/0.95',colorbalance=rs=0.03:bs=0.04:rh=0.05:bh=-0.03,vignette=PI/4.5",  # filtres ffmpeg d'étalonnage par style
    "paris": "eq=contrast=1.18:saturation=1.15:brightness=-0.03,curves=r='0/0 0.5/0.47 1/1':b='0/0.03 0.5/0.52 1/0.97',vignette=PI/5",
    "tokyo": "eq=contrast=1.08:saturation=0.85,colorbalance=rs=-0.05:bs=0.06:rh=0.05:bh=-0.04,curves=all='0/0.04 1/0.97'",
    "barcelona": "eq=contrast=1.12:saturation=1.3:brightness=0.02,colorbalance=rh=0.04:bh=-0.03",
}
FONT_BOLD = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
FONT_SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit("ffmpeg error:\n" + r.stderr[-1500:])

def has_audio(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=codec_type", "-of", "csv=p=0", p], capture_output=True, text=True)
    return bool(r.stdout.strip())

def seg(c, i, W, H, fps, style, tmp):
    out = f"{tmp}/s{i:03d}.mp4"
    dur = c["dur"]; sp = c.get("speed", 1.0); fx = c.get("fx", "")
    vf = [f"setpts=(PTS-STARTPTS)/{sp}", f"fps={fps}",
          f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}"]
    # étage 2 : mouvement de caméra / transition d'entrée (t = temps dans le plan)
    d = c.get("dir", 1)
    if fx == "zoom":   zf, cx, cy = f"1+0.14*t/{dur}", "(iw-W)/2", "(ih-H)/2"
    elif fx == "flash": zf, cx, cy = "1+0.18*max(0,1-t/0.3)", "(iw-W)/2", "(ih-H)/2"
    elif fx == "whip":  zf, cx, cy = "1.3", f"(iw-W)/2*(1+{d}*pow(max(0,1-t/0.22),2))", "(ih-H)/2"
    elif fx == "shake": zf, cx, cy = "1.1", "(iw-W)/2+26*sin(t*70)*max(0,1-t/0.4)", "(ih-H)/2+26*cos(t*83)*max(0,1-t/0.4)"
    else: zf = None
    if zf:
        vf.append(f"scale=w='trunc({W}*({zf})/2)*2':h=-2:eval=frame,crop={W}:{H}:x='{cx.replace('W',str(W))}':y='{cy.replace('H',str(H))}'")
    if fx == "whip": vf.append("avgblur=sizeX=70:enable='lt(t,0.2)'")
    if fx == "flash": vf.append("eq=brightness='max(0,1-5*t)':eval=frame")
    if fx == "strobe": vf.append("eq=brightness=0.55:contrast=1.4:enable='lt(t,0.3)*lt(mod(n,3),1)'")
    if fx == "glitch": vf.append("rgbashift=rh=-14:bh=14:gv=4:enable='lt(t,0.25)',noise=alls=40:allf=t:enable='lt(t,0.25)'")
    vf.append(GRADES.get(style, GRADES["paris"]))
    if style == "china2":  # halation (bloom) + grain pellicule
        vf.append("split[o][b];[b]gblur=sigma=35,eq=brightness=-0.12[bl];[o][bl]blend=c0_mode=screen:c0_opacity=0.22:c1_mode=normal:c1_opacity=1:c2_mode=normal:c2_opacity=1,noise=alls=7:allf=t+u")
    vf.append("format=yuv420p")
    cmd = ["ffmpeg", "-y", "-v", "error", "-ss", str(c.get("start", 0)), "-t", str(dur * sp), "-i", c["src"]]
    af = f"atempo={sp},atrim=0:{dur},aresample=44100"
    if has_audio(c["src"]):
        cmd += ["-vf", ",".join(vf), "-af", af]
    else:
        cmd += ["-f", "lavfi", "-t", str(dur), "-i", "anullsrc=r=44100:cl=stereo", "-vf", ",".join(vf), "-map", "0:v", "-map", "1:a"]
    cmd += ["-t", str(dur), "-r", str(fps), "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-c:a", "aac", "-ar", "44100", "-ac", "2", out]
    run(cmd); return out

def make_sfx(tmp):
    run(["ffmpeg","-y","-v","error","-f","lavfi","-i","anoisesrc=d=0.4:c=white:a=0.7","-af","highpass=f=500,lowpass=f=7000,afade=t=in:d=0.2,afade=t=out:st=0.2:d=0.2,aresample=44100",f"{tmp}/whoosh.wav"])
    run(["ffmpeg","-y","-v","error","-f","lavfi","-i","sine=f=55:d=0.5","-af","afade=t=out:st=0.05:d=0.45,volume=2.5,aresample=44100",f"{tmp}/boom.wav"])

def esc(t): return t.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\u2019").replace("%", "\\%")

def title_filters(titles, W, H, style):
    f = []
    for t in titles:
        a, b = t["t"], t["t"] + t["dur"]; en = f"between(t,{a},{b})"
        k = t.get("kind", "big"); txt = esc(t.get("text", ""))
        if k == "hook":  # titre rouge multi-lignes, fade in/out, lisible sur fond sombre
            y = t.get("y", 0.10)
            for j, (line, size) in enumerate(t["lines"]):
                fs = int(W * size); yy = int(H * y) + sum(int(W * l[1] * 1.15) for l in t["lines"][:j])
                al = f"min(1,(t-{a})/0.3)*min(1,({b}-t)/0.4)"
                pop = f"{fs}*(1+0.10*max(0,1-(t-{a})/0.35))"
                f.append(f"drawtext=fontfile={FONT_BOLD}:text='{esc(line)}':fontcolor=0xE10600:fontsize='{pop}':x=(w-text_w)/2:y={yy}:borderw={max(2,fs//28)}:bordercolor=black@0.55:shadowx=3:shadowy=4:shadowcolor=black@0.6:alpha='{al}'")
            continue
        if k == "time":  # horodatage discret "07:00 · Réveil"
            f.append(f"drawtext=fontfile={FONT_BOLD}:text='{txt}':fontcolor=white:fontsize={int(W*0.05)}:x=(w-text_w)/2:y=h*0.86:borderw=2:bordercolor=black@0.6:alpha='min(1,(t-{a})/0.2)*min(1,({b}-t)/0.2)'")
            continue
        if k == "big":
            col = t.get("color", "0xFFD400" if style != "barcelona" else "0xE10600")
            font = FONT_BOLD if style != "barcelona" else FONT_SERIF
            f.append(f"drawtext=fontfile={font}:text='{txt}':fontcolor={col}:fontsize={int(H*0.33)}:x=(w-text_w)/2:y=(h-text_h)/2:enable='{en}'")
            if t.get("small"):
                f.append(f"drawtext=fontfile={FONT_BOLD}:text='{esc(t['small'])}':fontcolor={col}:fontsize={int(H*0.08)}:x=(w-text_w)/2:y=h/2-{int(H*0.28)}:enable='{en}'")
        elif k == "outline":  # contour seul (simulé par bordure + remplissage transparent)
            f.append(f"drawtext=fontfile={FONT_BOLD}:text='{txt}':fontcolor=0xFFD400@0.0:borderw=4:bordercolor=0xFFD400@0.9:fontsize={int(H*0.22)}:x=(w-text_w)/2:y=(h-text_h)/2:enable='{en}'")
        elif k == "sub":
            f.append(f"drawtext=fontfile={FONT_SERIF}:text='{txt}':fontcolor=white:fontsize={int(H*0.07)}:x=(w-text_w)/2:y=h*0.62:enable='{en}'")
    return f

def main():
    spec = json.load(open(sys.argv[1])); outp = sys.argv[2]
    W, H = spec.get("size", [1920, 1080]); fps = spec.get("fps", 30); style = spec.get("style", "paris")
    with tempfile.TemporaryDirectory() as tmp:
        segs = [seg(c, i, W, H, fps, style, tmp) for i, c in enumerate(spec["clips"])]
        lst = f"{tmp}/l.txt"; open(lst, "w").write("".join(f"file '{s}'\n" for s in segs))
        vf = title_filters(spec.get("titles", []), W, H, style)
        if spec.get("rec_overlay") or style == "tokyo":
            vf += [f"drawtext=fontfile={FONT_BOLD}:text='REC.':fontcolor=white:fontsize={int(H*0.035)}:x=(w-text_w)/2:y=h*0.46",
                   f"drawtext=fontfile={FONT_BOLD}:text='++':fontcolor=white:fontsize={int(H*0.03)}:x=w*0.06:y=h*0.5",
                   f"drawtext=fontfile={FONT_BOLD}:text='++':fontcolor=white:fontsize={int(H*0.03)}:x=w*0.94-text_w:y=h*0.5"]
        total = sum(c["dur"] for c in spec["clips"])
        fo = spec.get("fade_out", 0.0)
        if fo: vf.append(f"fade=t=out:st={total-fo}:d={fo}")
        cmd = ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst]
        music = spec.get("music"); ra = spec.get("rush_audio", 0.35)
        parts, labels, k = [f"[0:a]volume={ra}[r]"], ["[r]"], 1
        if music:
            cmd += ["-i", music]; parts.append(f"[{k}:a]volume=1.0[m]"); labels.append("[m]"); k += 1
        if spec.get("sfx", True):
            make_sfx(tmp); t = 0.0
            for c in spec["clips"]:
                fx = c.get("fx", "")
                if fx in ("flash", "whip", "glitch", "strobe", "shake") and t > 0:
                    cmd += ["-i", f"{tmp}/whoosh.wav"]; ms = max(0, int((t - 0.2) * 1000))
                    parts.append(f"[{k}:a]volume={0.5 if fx!='flash' else 0.7},adelay={ms}|{ms}[w{k}]"); labels.append(f"[w{k}]"); k += 1
                if fx == "flash" and t > 0:
                    cmd += ["-i", f"{tmp}/boom.wav"]; ms = int(t * 1000)
                    parts.append(f"[{k}:a]volume=0.9,adelay={ms}|{ms}[w{k}]"); labels.append(f"[w{k}]"); k += 1
                t += c["dur"]
        tail = f"afade=t=out:st={total-(fo or 0.5)}:d={fo or 0.5}"
        parts.append("".join(labels) + f"amix=inputs={len(labels)}:duration=first:normalize=0,{tail}[a]")
        cmd += ["-filter_complex", ";".join(parts), "-map", "0:v", "-map", "[a]"]
        if vf: cmd += ["-vf", ",".join(vf)]
        cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-t", str(total), outp]
        run(cmd)
    print("OK ->", outp)

if __name__ == "__main__":
    main()
