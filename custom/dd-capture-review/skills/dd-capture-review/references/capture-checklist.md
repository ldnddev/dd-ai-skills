# Capture checklist

Owner: Vor Loom (`dd-capture-review`). This file is the single source for the capture checklist. Other skills, such as `dd-godot-device-gate`, link to it. Do not copy it; if it changes, only this file changes.

Link to a single item by its ID (for example "capture-checklist.md, C4").

A capture is **good to judge** only when every item that affects the question passes. Mark each item PASS, FAIL or N/A with a one-line note. Any FAIL on an item that matters means the check is **NEEDS RECAPTURE**, and the report says what to change. Never judge around a failed item.

| ID | Item | Pass when |
|---|---|---|
| C1 | Scale | **1 px = 1 lp.** The capture is at the native lp scale, or the exact factor is known and written down (never a guess). No downscale before measuring. |
| C2 | Frame rate | **At least 60 fps**, and constant. Variable frame rate is flagged (`ffmpeg-recipes.md`, "Probe"). If the app runs at 60 and the clip is lower, the clip cannot show a 60 fps move. |
| C3 | A/B sync | Same build pair, **same seed**, both started together, and aligned on the first gameplay frame (`ab-alignment.md`). The report states the lag in frames. |
| C4 | Subject in frame | The subject is **in frame for the whole move**, with at least 1 s of lead-in and 1 s after it. It is not cut off by the viewport, the screen edge, a notch or safe area, or a camera that stops (for example at level end). |
| C5 | Per-frame log | For **any timing under 0.2 s** (12 frames at 60 fps), there is a per-frame log from the build (tick or time, position, heading, bank, state, whatever the move uses). The log decides; the video cross-checks. |
| C6 | Scenario reaches the move | The test setup lets the move happen. For example a boss or target is not killed before it acts (use god-mode or no-fire), and the scripted input actually triggers the move. |
| C7 | Image quality | Frames are sharp enough to measure: no motion-blur filter, no auto-scaling, and no compression that hides the thing under review. If values matter (contrast), a PNG frame or a lossless capture is preferred over lossy video. |
| C8 | Provenance | Recorded: device and model, build id or commit, seed, scenario, date and time (America/Chicago), file name and `sha256sum`. |
| C9 | Evidence folder | Raw capture is kept untouched. Extracted frames, crops and the report go in a separate evidence folder. |

## Notes per item

### C1 Scale and the RedMagic 8 Pro

dd_airraid is authored on a 960×540 base with integer scaling and 64 px tiles. Measure in **lp** (logical pixels), the unit the game uses.

On the RedMagic 8 Pro (NX729J) the phone captures are 2480×1116 over a 1240×558 lp viewport, so **1 lp is about 2 phone px**. The play area is x 20–1219 and y 9–548, so it is **1200 lp wide**. A change of "2–4 phone px" is 1–2 lp.

Another device has another factor. Compute it from the capture size and the viewport size before measuring, and write it in the report. Do not reuse the 8 Pro numbers on a different phone.

### C2 Frame rate

At 60 fps one frame is 16.7 ms. A move under 0.2 s is fewer than 12 frames. A 30 fps clip has half of those and can hide a one-frame error. Phone screen recordings can be variable frame rate, so check the timestamps, not only the stated rate.

### C3 A/B sync

- Same build means the two commits under comparison, and nothing else changed (device, settings, scenario).
- Same seed means any random spawn, drift or weather is identical in both takes.
- Start together, then find the first gameplay frame in each clip and the residual lag by cross-correlation. See `ab-alignment.md`.
- A side-by-side that is not aligned is not evidence. It is reported as NEEDS RECAPTURE or realigned and labelled.

### C4 Subject in frame

Check the first and last frame of the window, and one frame in the middle, for the subject and for any clipped edge. If the viewport or camera cuts the subject, any size, position or centroid measured is skewed.

### C5 Per-frame log

Sync the log to the capture: record the tick or time of the first gameplay frame in both. Quote values from the log, with the frame number, in the report. If the build has no log for the move, ask for one and mark the check NEEDS RECAPTURE.

### C6 Scenario reaches the move

Before the recording, write the move to be seen and the condition that makes it happen. Then check in the first pass that it did happen.

### C8 Provenance

No serials, account values or hostnames in anything committed or shared. Use device model names and placeholders.
