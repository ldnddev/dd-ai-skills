# Lessons from the dd_airraid reviews (#72–#77)

Owner: Vor Loom (`dd-capture-review`). Each lesson is something that cost a review round, and the check that prevents it. Most map to a checklist item (`capture-checklist.md`).

| # | What went wrong | Check that prevents it | Item |
|---|---|---|---|
| 1 | **Clips missing the move.** The recording started late or ended early, so the turn, roll, drop or blast was not in it. | Ask for at least 1 s of lead-in and 1 s after. Open the first, middle and last frame of the window before anything else. If the move isn't there, NEEDS RECAPTURE. | C4, C6 |
| 2 | **Unsynced side-by-sides.** Before and after were laid next to each other from different start points, so the difference was timing, not the change. | Align on the first gameplay frame and refine by cross-correlation. Report the lag in frames. Label a realigned side-by-side as realigned. | C3 |
| 3 | **Boss killed before it turns.** The scripted sortie shot the boss before the move under review, so the capture had nothing to judge. | Use **god-mode or no-fire** in the test scenario, and confirm in the first pass that the move happens. | C6 |
| 4 | **Stills that miss the subject.** A still was taken at a fixed time and the subject was elsewhere, or the camera had stopped. Frames after a camera stop at level end are not valid. | Lock the capture on the subject, or choose the frame from the log (the tick the move peaks). Check the subject and the camera at the chosen frame. | C4, C5 |
| 5 | **Wave foam mistaken for a ring.** Foam and shoreline looked like the bomb ripple, and a missing ring looked like a drawn one. | Verify overlays: difference the effect frame against the same frame with the effect off, or read the effect radius from the log. Only what shows in the difference is the effect. | `ffmpeg-recipes.md`, "Overlay check" |
| 6 | **Viewport clipping skewed measurements.** A viewport, notch or camera edge cut the subject, so sizes and gaps read wrong. | Check all four edges of the frame against the play area. Do not measure a subject that touches the clip edge. | C4 |
| 7 | **8 Pro scale.** Phone px were quoted as if they were lp. | On the RedMagic 8 Pro (NX729J), 2480×1116 over 1240×558 lp, so **1 lp is about 2 phone px**. The play area is x 20–1219, y 9–548: **1200 lp wide**. Convert before comparing to a spec in lp, and use another factor on another phone. | C1 |
| 8 | **Native crops vs nearest-neighbour 2x.** An enlarged crop was measured, or a smooth enlargement made a thin line look wider or softer than it is. | Measure on the native 1× crop. Enlarge with `flags=neighbor` only to look, and divide any count by the factor. | `ffmpeg-recipes.md`, "Crop" |
| 9 | **Visual centroid vs game position.** A sprite is drawn off-centre inside its frame, so the node position and what the eye sees differ. On the 4x bomb, the flash read about 80 px above the crater because the old frames were drawn off-centre. | Say which one a rule is about. Measure the visual centroid from pixels and read the game position from the log. Report both when they differ. | `report-format.md` |

## Related habits

- **A short move is a log question.** Under 0.2 s, ask for the per-frame log first. The video then only confirms it (C5).
- **Same stills, same spot.** When a build is recaptured, use the same scenario, seed and frame window so the before and after compare.
- **Say what was not seen.** Stills from the box are not a phone check. A phone check waits for Jared's go-ahead. Both go under **Unverified** in the report.
- **Leftovers go on their own tickets.** If the capture shows a second problem, it does not widen the review.
