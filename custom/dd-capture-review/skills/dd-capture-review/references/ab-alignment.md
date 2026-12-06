# A/B time alignment

Owner: Vor Loom (`dd-capture-review`). Use for two takes of the same scenario (before and after a PR, or two builds). The goal is to know, in frames, how far apart the two clips are, so frame N of A is the same game moment as frame N of B.

## Before recording (this is most of the work)

1. **Same build pair, same device, same settings.** Write both commits down (C8).
2. **Same seed.** Anything random (spawns, drift, weather) must repeat. If the build has no seed switch, the A/B cannot be aligned by time, so say so and use the per-frame log instead.
3. **Start together.** Same start state, same scripted input, same start of recording relative to the launch. Prefer a scripted trigger over a human tap.
4. **Leave a lead-in** of at least 1 s of non-gameplay (menu or loading) and 1 s after the move, so the first gameplay frame is inside the clip.

## 1. Find the first gameplay frame in each clip

Print one brightness value per frame (whole frame), then find the first frame that jumps away from the menu or loading frame.

`$EV` is the same evidence folder as in `ffmpeg-recipes.md`. Create it first if you have not already:

```bash
EV=evidence/<ticket>-<name>
mkdir -p "$EV"
```

Write one line of YAVG (mean luma) per frame into that folder. These text files are a filter side effect (`metadata=print:file=`), so ffmpeg `-n` does not protect them: a rerun overwrites the named file.

```bash
ffmpeg -v error -i A.mp4 -vf "signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=$EV/A.yavg.txt" -f null -
ffmpeg -v error -i B.mp4 -vf "signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=$EV/B.yavg.txt" -f null -
```

Check the frame the script reports by extracting it (`ffmpeg-recipes.md`) and looking at it. If a splash or fade makes the jump ambiguous, pick a more specific cue by eye (the first frame the plane or HUD appears) and record that frame number instead.

The difference of the two first-gameplay frame numbers is the **coarse lag**.

## 2. Refine by cross-correlation

Inside the gameplay part only, correlate the two brightness series and read the lag with the best score. This catches a few frames of start jitter.

The snippet is Python 3 standard library only. It reads the two text files from step 1, prints the lags, and writes nothing. It is shown here to read and copy into a throwaway file, not as a script shipped in the plugin.

```python
import re, sys

def series(path):
    # one YAVG value per frame, in frame order, from ffmpeg's metadata=print output
    return [float(v) for v in re.findall(r"lavfi\.signalstats\.YAVG=([-\d.]+)", open(path).read())]

def first_change(s, thresh=3.0):
    # first frame that differs from frame 0 by more than thresh (menu -> gameplay)
    return next((i for i, v in enumerate(s) if abs(v - s[0]) > thresh), None)

def lag_scores(a, b, max_lag=120):
    # score for each lag L, where b[i + L] should match a[i]; normalised cross-correlation
    def norm(s):
        m = sum(s) / len(s)
        sd = (sum((v - m) ** 2 for v in s) / len(s)) ** 0.5 or 1.0
        return [(v - m) / sd for v in s]
    a, b = norm(a), norm(b)
    out = []
    for lag in range(-max_lag, max_lag + 1):
        pairs = [(a[i], b[i + lag]) for i in range(len(a)) if 0 <= i + lag < len(b)]
        if len(pairs) >= 30:
            out.append((sum(x * y for x, y in pairs) / len(pairs), lag))
    return sorted(out, reverse=True)

fa, fb = series(sys.argv[1]), series(sys.argv[2])
ga, gb = first_change(fa), first_change(fb)
print("first gameplay frame A, B:", ga, gb, "-> coarse lag", None if None in (ga, gb) else gb - ga)
top = lag_scores(fa[ga:], fb[gb:], max_lag=30)[:2]   # fine lag, inside gameplay only
print("fine lag (frames) and score, best then runner-up:", [(l, round(s, 3)) for s, l in top])
```

Run: `python3 align.py "$EV/A.yavg.txt" "$EV/B.yavg.txt"` (the two files from step 1). On a synthetic pair with a 0.5 s and a 0.8 s menu it printed coarse lag 18 and fine lag 0.

How to read it:

- **Fine lag 0 or ±1 frame**: aligned. Trim at the first gameplay frames and compare.
- **Fine lag of 2 or more frames**, or **fine lag that disagrees with the coarse lag by more than 2**: the takes drift. Do not average it away. Report NEEDS RECAPTURE, or realign on a named game event and label the side-by-side as realigned.
- **Runner-up score close to the best** (within about 0.1; this is a working threshold, not a standard): the series has no distinctive event, so the lag is ambiguous. Pick a named event (a bomb drop, a flash, a spawn) and align on it by eye and by the log.
- The brightness series only sees large visible changes. Use a crop of the part of the screen where the move happens (`crop=w:h:x:y,signalstats,...`) when the whole-frame value is dominated by background.

## 3. Build the aligned side-by-side

Use the lead-in frame numbers from step 1 (here A starts at 30 and B at 48):

```bash
ffmpeg -n -i A.mp4 -i B.mp4 -filter_complex \
 "[0:v]trim=start_frame=30,setpts=PTS-STARTPTS[a];[1:v]trim=start_frame=48,setpts=PTS-STARTPTS[b];[a][b]hstack=inputs=2,trim=end_frame=120" \
 -c:v libx264 -crf 12 -pix_fmt yuv420p "$EV/sbs_aligned.mp4"
```

- Both inputs must have the same height. If they don't, fix the capture; don't scale one of them.
- The side-by-side is for the eye. Measure from the native frames of A and B (`ffmpeg-recipes.md`), not from the side-by-side.
- The side-by-side is 2× wide. Label which side is A (before) and which is B (after) in the report.

## 4. Record it

In the report: the two file names, the commits, the seed, the first gameplay frame of each, the coarse lag, the fine lag and its runner-up score, and what you did about any drift.
