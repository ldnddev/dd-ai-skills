"""FFmpeg-only cut from the same inputs as the Remotion template (no Node needed).

Usage: python ffmpeg_fallback.py <shots.json> <captions.srt> <assets-dir> <vo.wav> <out.mp4> [--sans-family Inter]
assets-dir holds the screenshots, logos and the font files named in shots.json (the Remotion public/ folder works).
Static shots (no push: FFmpeg zoompan jitters), crossfades centred on each cut, captions burned with libass
(white, thin dark outline, lower third). Run final_encode.sh on the result. Stdlib only.
"""
import argparse
import json
import subprocess
import tempfile
from pathlib import Path

ap = argparse.ArgumentParser()
for x in ("shots", "srt", "assets", "vo", "out"): ap.add_argument(x)
ap.add_argument("--sans-family", default="Inter")
a = ap.parse_args()
sp = json.load(open(a.shots)); th = sp["theme"]; A = Path(a.assets).resolve()
W, H, X, END = sp["width"], sp["height"], sp["crossfade"], sp["total"]
hx = lambda c: "0x" + c.lstrip("#")
BG, BORDER, TXT, MUTED, ACC = (hx(th[k]) for k in ("bg", "border", "text", "muted", "accent"))
MONO, SANS = str(A / sp["fonts"]["mono"]), str(A / sp["fonts"]["sans"])
tmp = Path(tempfile.mkdtemp(prefix="promo-ff-"))

def ff(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True)

def textfile(s):
    p = tmp / f"t{abs(hash(s))}.txt"; p.write_text(s); return str(p)

def dt(text, font, size, color, y):
    return f"drawtext=fontfile='{font}':textfile='{textfile(text)}':fontsize={size}:fontcolor={color}:x=(w-text_w)/2:y={y}"

def still(i, s):
    out = str(tmp / f"s{i}.png"); bg = ["-f", "lavfi", "-i", f"color=c={BG}:s={W}x{H}"]
    k = s["kind"]
    if k == "phones":
        w, h, n = s.get("w", 405), s.get("h", 720), len(s["srcs"])
        ins, fc, gap = [], [], 72
        total_w = n * (w + 4) + (n - 1) * gap; x0 = (W - total_w) // 2; prev = "0"
        for j, src in enumerate(s["srcs"]):
            ins += ["-i", str(A / src)]
            fc.append(f"[{j+1}]scale={w}:{h}:flags=lanczos,pad={w+4}:{h+4}:2:2:color={BORDER}[p{j}]")
            fc.append(f"[{prev}][p{j}]overlay={x0 + j * (w + 4 + gap)}:48[o{j}]"); prev = f"o{j}"
        ff(*bg, *ins, "-filter_complex", ";".join(fc), "-map", f"[{prev}]", "-frames:v", "1", out)
    elif k == "image":
        pad = f",pad={s['w']+4}:{s['h']+4}:2:2:color={BORDER}" if s.get("border") else ""
        ff(*bg, "-i", str(A / s["src"]), "-filter_complex",
           f"[1]scale={s['w']}:{s['h']}:flags=lanczos{pad}[f];[0][f]overlay=(W-w)/2:{s['top']}", "-frames:v", "1", out)
    elif k == "text":
        vf = ",".join(dt(l, MONO, 76, TXT, 250 + 140 * j) for j, l in enumerate(s["lines"]))
        vf += f",drawbox=x=(iw-120)/2:y={250 + 140 * len(s['lines'])}:w=120:h=4:color={ACC}:t=fill"
        ff(*bg, "-vf", vf, "-frames:v", "1", out)
    elif k == "brand":
        parts = []
        if s.get("icon"):
            ins = ["-i", str(A / s["icon"])]; parts.append("[1]scale=300:300:flags=lanczos[i];[0][i]overlay=(W-w)/2:120")
        else:
            ins = []; parts.append("[0]null")
        chain = parts[0] + "," + dt(s["title"], MONO, 84, TXT, 450)
        if s.get("subtitle"): chain += "," + dt(s["subtitle"], SANS, 40, MUTED, 580)
        ff(*bg, *ins, "-filter_complex", chain, "-frames:v", "1", out)
    return out

shots = sp["shots"]; inputs = []; fc = []; prev = "0:v"
for i, s in enumerate(shots):
    start = s["start"]; nxt = shots[i + 1]["start"] if i < len(shots) - 1 else END
    d = (nxt - start) + (X / 2 if i > 0 else 0) + (X / 2 if i < len(shots) - 1 else 0)
    inputs += ["-loop", "1", "-framerate", str(sp["fps"]), "-t", f"{d:.3f}", "-i", still(i, s)]
    if i > 0:
        fc.append(f"[{prev}][{i}:v]xfade=transition=fade:duration={X}:offset={start - X / 2:.3f}[x{i}]"); prev = f"x{i}"
n = len(shots)
if sp.get("endFade"):
    fc.append(f"[{prev}]fade=t=out:st={END - sp['endFade']:.3f}:d={sp['endFade']}:color={BG}[ef]"); prev = "ef"
style = (f"FontName={a.sans_family},FontSize=15,PrimaryColour=&H00FFFFFF,OutlineColour=&H60101018,"
         "BorderStyle=1,Outline=1.2,Shadow=0,Alignment=2,MarginV=30,Spacing=0.2")
fc.append(f"[{prev}]format=yuv420p,subtitles='{Path(a.srt).resolve()}':fontsdir='{A}':force_style='{style}'[v]")
ff(*inputs, "-i", a.vo, "-filter_complex", ";".join(fc), "-map", "[v]", "-map", f"{n}:a", "-t", str(END),
   "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-r", str(sp["fps"]), "-c:a", "aac", "-b:a", "192k", a.out)
print("wrote", a.out)
