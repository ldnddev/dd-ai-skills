# Review checklist (run before anything goes to Astra or Jared)

## Contact sheet (before the full render)
- [ ] `scripts/contact_sheet.py` PNG built from the bundle at scene/shot starts, clicks, caption changes and the main cut, and opened. Fix layout or timing problems here, not after a 1-minute render.
- [ ] For a revision: the same marks from the previous cut (`--video`), compared side by side.

## Stills (3-4 frames minimum, open each one)
- [ ] Opening, one mid-shot per feature line, end card. Add a crossfade frame if a cut looks busy.
- [ ] Last 4 s: frames every 0.5 s. The end card and final caption stay fully visible until total - endFade, and the video ends about 1 s after the last word, with no blank tail.
- [ ] Captions legible: two lines max, never touching the screenshot, outline visible on the background.
- [ ] Nothing private on screen: real names, emails, calendar entries, notification text. Use the already-blurred store set.
- [ ] Borders thin and square, no glass, no heavy rounded corners, colors from the app's theme.

## Full watch-through (whole video, with sound)
- [ ] Every VO claim is visible on screen during its line. Example: "your calendar" needs a frame that shows the calendar widget.
      If no existing asset shows it, rewrite the line to match the screen and re-run VO, Whisper and captions.
- [ ] Every claim is in the README, store copy or site. No performance claims, no unbuilt features, no unverified "free".
- [ ] Caption text matches the script word for word, including punctuation (caption-check.txt CHECK list is empty or explained).
- [ ] Product and business names exact: e.g. the product name, ldnddev.
- [ ] Audio: -16 LUFS integrated (final_encode.sh prints it), no clipping, VO in sync with captions.
- [ ] Main cut on the drop: `find_drop.py` on the music stem reports `cut_minus_drop_beats` 0, or the report explains why not.
- [ ] After a template, dependency or Chrome change: two raw renders are `DETERMINISTIC` (`det_check.py`).
- [ ] 1920x1080, 30 fps, H.264 yuv420p + AAC 48 kHz; length within the brief.

## Report
- Path, duration, what changed, final caption text, blocked shots (listed, not faked), times per step (CT).
