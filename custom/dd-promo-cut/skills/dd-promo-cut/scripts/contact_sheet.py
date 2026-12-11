"""Key-frame contact sheet (PNG) to review BEFORE the full render (dd-promo-cut).
Picks frames at scene/shot starts, click moments, caption (cue) changes and any named marks, grabs only those
frames, and tiles them with frame number, time and label.

Frame sources (pick one):
  --remotion-bundle DIR --comp ID   stills from a Remotion bundle (`npx remotion bundle src/index.ts --out-dir DIR` once;
                                    about 1.5 s per still on the box). Add --browser-executable /usr/bin/google-chrome if needed.
  --video FILE                      frames from an existing render (use it to compare against the previous cut)
Marks (combine freely):
  --cues cues.json                  every cue start ("cue N")
  --shots shots.json                every shot start ("shot N: kind")
  --marks "5.5:main cut,18.46:click Copy link"
  --timeline timeline.json          {"scenes":[{name,a,b}], "clicks":[t], "marks":[{t,label}]}
Example:
  python contact_sheet.py --remotion-bundle work/bundle --comp PromoV6 --cues src/cues.json --marks "5.5:main cut" --out frames/contact.png
"""
import argparse, json, os, subprocess, tempfile
from PIL import Image, ImageDraw, ImageFont
ap = argparse.ArgumentParser()
for k in ['remotion-bundle', 'comp', 'video', 'cues', 'shots', 'marks', 'timeline', 'out', 'title', 'browser-executable']: ap.add_argument('--' + k)
ap.add_argument('--fps', type=float, default=30); ap.add_argument('--cols', type=int, default=4); ap.add_argument('--until', type=float)
a = ap.parse_args(); fps = a.fps; marks = []
if a.cues: marks += [(c['start'], f'cue {i}') for i, c in enumerate(json.load(open(a.cues)))]
if a.shots:
    sh = json.load(open(a.shots)); sh = sh.get('shots', sh) if isinstance(sh, dict) else sh
    marks += [(s['start'], f"shot {i}: {s.get('kind', '')}") for i, s in enumerate(sh)]
if a.marks: marks += [(float(m.split(':', 1)[0]), m.split(':', 1)[1] if ':' in m else 'mark') for m in a.marks.split(',') if m.strip()]
if a.timeline:
    tl = json.load(open(a.timeline)); fps = tl.get('meta', {}).get('fps', fps)
    marks += [(s['a'], f"scene: {s['name']}") for s in tl.get('scenes', [])] + [(c, 'click') for c in tl.get('clicks', [])] + [(m['t'], m['label']) for m in tl.get('marks', [])]
if a.until is not None: marks = [m for m in marks if m[0] < a.until]
if not marks: raise SystemExit('no marks: pass --cues, --shots, --marks or --timeline')
if not a.out: raise SystemExit('pass --out frames/contact.png')
if not (a.remotion_bundle or a.video): raise SystemExit('pass --remotion-bundle DIR --comp ID, or --video FILE')
byf = {}
for t, lab in sorted(marks): byf.setdefault(round(t * fps), []).append(lab)
frames = sorted(byf); tmp = tempfile.mkdtemp(); path = lambda f: os.path.join(tmp, f'f{f:05d}.png')
for f in frames:
    if a.remotion_bundle:
        cmd = ['npx', 'remotion', 'still', a.remotion_bundle, a.comp, path(f), f'--frame={f}', '--log=error']
        if a.browser_executable: cmd.append(f'--browser-executable={a.browser_executable}')
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL)
    elif a.video:
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', a.video, '-vf', f'select=eq(n\\,{f})', '-frames:v', '1', path(f)], check=True)
TW, TH, LH = 480, 270, 46; cols = a.cols; rows = (len(frames) + cols - 1) // cols
sheet = Image.new('RGB', (cols * TW, rows * (TH + LH) + 40), '#1C1E21'); d = ImageDraw.Draw(sheet)
F = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
font, big = (ImageFont.truetype(F, 15), ImageFont.truetype(F, 20)) if os.path.exists(F) else (ImageFont.load_default(), ImageFont.load_default())
d.text((10, 9), a.title or os.path.basename(a.out), fill='#FFFFFF', font=big)
for i, f in enumerate(frames):
    x, y = (i % cols) * TW, 40 + (i // cols) * (TH + LH)
    if os.path.exists(path(f)): sheet.paste(Image.open(path(f)).convert('RGB').resize((TW, TH)), (x, y))
    else: d.text((x + 10, y + 10), 'MISSING FRAME', fill='#FF5555', font=big)
    d.text((x + 6, y + TH + 4), f'f{f}  t={f / fps:.2f}s', fill='#FFFFFF', font=font)
    d.text((x + 6, y + TH + 23), '; '.join(dict.fromkeys(byf[f]))[:58], fill='#A0A4A8', font=font)
os.makedirs(os.path.dirname(a.out) or '.', exist_ok=True); sheet.save(a.out); print(a.out, len(frames), 'frames')
