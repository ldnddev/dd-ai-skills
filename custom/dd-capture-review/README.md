# dd-capture-review — frame-accurate review of device captures

Owner: Vor Loom. Only Vor Loom uses this skill; other assistants skip it.

Playbook for judging motion and visuals from device captures (dd_airraid phone captures, and other app or game screen recordings) with numbers instead of impressions:

- ffmpeg frame extraction at native lp scale (1 px = 1 lp, no downscale)
- A/B time alignment (same build, same seed, start together, first gameplay frame, cross-correlation)
- contrast sampling with the [dd_wcag](https://github.com/ldnddev/dd_wcag) method (text 4.5:1, non-text 3:1, dual-edge). It points to dd_wcag and does not reimplement it.
- a **capture checklist** that other skills can link
- a review report format: PASS / FAIL / NEEDS RECAPTURE per check, measured numbers, an evidence folder, unverified items, leftovers as separate tickets
- lessons from the dd_airraid reviews of #72–#77

**Documentation only.** No scripts, hooks, `install.sh`, `package.json` or network calls. The documented commands use `ffmpeg`, `ffprobe` and standard shell tools; one reference carries a short Python (standard library only) snippet as a code block, not as a file to run.

## Not a duplicate

- `dd-godot-device-gate` (Sten Forge) is the dd_airraid performance, pixel and touch gate. It links `references/capture-checklist.md` instead of copying it.
- `dd-vreg` compares a website on staging and production.
- No overlap with `dd-a11y`, `dd-designmd`, `dd-app-icon` or `dd-interface-review`.

## Install — Claude Code plugin

```bash
/plugin marketplace add ldnddev/dd-ai-skills
/plugin install dd-capture-review@dd-skills
```

For other agents, copy `skills/dd-capture-review/` (SKILL.md and `references/`) into the skill library. There is no `install.sh`, because nothing needs to run.

## Files

- `skills/dd-capture-review/SKILL.md` — when to use it, the workflow, and the rules
- `skills/dd-capture-review/references/capture-checklist.md` — the capture checklist (the section other skills link)
- `skills/dd-capture-review/references/ffmpeg-recipes.md` — probe, extract, crop, enlarge, sample, sheet and overlay-check commands
- `skills/dd-capture-review/references/ab-alignment.md` — A/B time alignment, with a stdlib-only lag snippet
- `skills/dd-capture-review/references/report-format.md` — the review output format and template
- `skills/dd-capture-review/references/lessons.md` — lessons from the dd_airraid #72–#77 reviews

Ticket: ldnddev/team#269.
