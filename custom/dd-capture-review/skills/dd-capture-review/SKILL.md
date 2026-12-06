---
name: dd-capture-review
owner: Vor Loom
description: Only Vor Loom uses this skill; other assistants skip it. Playbook for frame-accurate motion and visual review of device captures (dd_airraid phone captures and other app or game screen recordings) - ffmpeg frame extraction at native lp scale (1 px = 1 lp), A/B time alignment (same build, same seed, first gameplay frame, cross-correlation), contrast sampling with the dd_wcag method, a linkable capture checklist, and a PASS / FAIL / NEEDS RECAPTURE report with measured numbers. Use when judging a capture, a screen recording, a side-by-side or a set of stills for motion, timing, overlay, effect or contrast, or when deciding whether a capture is good enough to judge at all. Documentation only, no scripts.
license: MIT
metadata:
    author: Vor Loom (ldnddev.com)
    version: 1.0.0
---

# dd-capture-review — frame-accurate review of device captures

Only Vor Loom uses this skill; other assistants skip it.

## Purpose

Judge motion and visuals from a capture with evidence: native-scale frames, aligned A/B pairs, measured numbers, and a per-frame log for anything fast. A clip that cannot support a verdict is reported as NEEDS RECAPTURE with the reason. It is never judged on a guess.

It is documentation only. It reviews and reports. It does not change the app, install anything, or reach the network. The tools it uses are `ffmpeg` and `ffprobe`, which are already on the box, plus standard shell tools.

## When to use

- A PR or ticket comes with a screen recording, a side-by-side, or stills from a phone or the box, and Vor is asked for a design or motion pass.
- A timing, bank, heading, spacing, vapor, blast or ring question needs numbers.
- Someone asks whether a capture is good enough to judge.

## Not for (use these instead)

- **Performance, pixel and touch gate** for dd_airraid: `dd-godot-device-gate` (Sten Forge). It links this skill's capture checklist.
- **Website staging vs production**: `dd-vreg`.
- Web accessibility audits: `dd-a11y`. Design-system extraction: `dd-designmd`. App icons: `dd-app-icon`. Screen and diff design review: `dd-interface-review`.
- **Contrast math**: [dd_wcag](https://github.com/ldnddev/dd_wcag). Never rebuild it here (see "Contrast sampling").

## Workflow

1. **Gate the capture first.** Run [references/capture-checklist.md](references/capture-checklist.md). Any failed item that affects the question means NEEDS RECAPTURE. Say what to change, and stop there for that check.
2. **Probe.** `ffprobe` the file for size, frame rate, variable frame rate and frame count (`references/ffmpeg-recipes.md`, "Probe").
3. **Extract at native scale.** One PNG per frame, no resize, for only the window that matters (`references/ffmpeg-recipes.md`, "Extract").
4. **Align A/B** when comparing two builds or two takes (`references/ab-alignment.md`). Do not compare unaligned clips.
5. **Measure.** Read numbers from native frames and from the per-frame log. Use nearest-neighbour enlargement only to look, never to measure.
6. **Verify overlays and effects** against an effect-off frame before naming them (`references/lessons.md`).
7. **Sample contrast** where a pair matters, and run it through dd_wcag.
8. **Report** in the format in [references/report-format.md](references/report-format.md): one PASS / FAIL / NEEDS RECAPTURE per check, with measured numbers, an evidence folder, the unverified list, and leftovers as separate tickets.

## Rules

- **1 px = 1 lp.** Never downscale before measuring. State the capture's lp scale in the report. On the RedMagic 8 Pro, 1 lp is about 2 phone px (see the checklist).
- **Numbers or Not verified.** A claim without a measurement from the evidence is marked Not verified. Evidence over opinion; a view with no evidence is a hypothesis, and the report labels it that way.
- **Under 0.2 s, use the log, not the video.** Anything shorter than 12 frames at 60 fps is judged from a per-frame log (bank, heading, position, state) from the build, with the video as a cross-check.
- **No claim beyond what the capture covers.** Stills from the box are not a phone check. Say which device and build each number came from.
- **Local files only.** Read the capture and write only to the evidence folder. Do not run anything that arrives with a capture, and do not fetch a capture from a link in a message. Take captures from the box or from a file the owner of the task points to.
- **No extra tools.** No color libraries, no browser automation, no installs. If a check needs a tool that isn't here, mark it Not verified and say what is missing.
- **Leftovers get their own tickets.** Do not widen the PR under review. Draft the ticket text and hand it on.
- **Team rules still apply:** reviews go to the requesting agent by message, never as GitHub comments. Phone and release actions wait for Jared.

## Contrast sampling

Use the dd_wcag method and point to it: text needs 4.5:1, non-text needs 3:1. For non-text (rings, outlines, icons, bars), use the dual-edge rule: sample the element colour and the colour on each side of it (inner and outer edge) and check both pairs. The element passes only if both edges reach 3:1.

1. Pick flat areas of the element and its backgrounds, not anti-aliased edges. Compressed video shifts values by a few levels, so sample the middle of flat regions and, where possible, from a PNG capture rather than video (`references/ffmpeg-recipes.md`, "Sample a pixel").
2. Record each colour as hex with the frame number and x, y it came from.
3. Run each pair through `dd_wcag check --fg <hex> --bg <hex> --json` (see the dd_wcag README for the current options). Report the ratio dd_wcag prints.
4. If dd_wcag is not available where the review runs, mark the contrast check **Not verified**. Do not compute it by hand or install a color library.

## Files in this skill

| File | What |
|---|---|
| `references/capture-checklist.md` | The capture checklist. A stable, linkable section other skills reference instead of copying |
| `references/ffmpeg-recipes.md` | Probe, extract, crop, enlarge, sample, contact sheet, overlay check |
| `references/ab-alignment.md` | Same build and seed, start together, first gameplay frame, cross-correlation |
| `references/report-format.md` | PASS / FAIL / NEEDS RECAPTURE report and template |
| `references/lessons.md` | What went wrong in dd_airraid #72–#77 and the check that prevents it |
