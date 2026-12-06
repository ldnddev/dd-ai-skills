# dd-godot-device-gate — dd_airraid perf and device gate

Owner: Sten Forge. Only Sten Forge uses this skill; other assistants skip it.

Runbook for the gate a dd_airraid (Godot 4.7) PR passes before it is marked ready for review:

1. **Live frame A/B on Jared's PC** against the last merged build: temp folder, repo read-only, live-display `xvfb-run` shim, `tests/frame_gate.py --ab`, pass rules (p99 ≤ 33 ms, within 10% of base, no frame over 100 ms, no freeze ≥ 1 s), cleanup, logs back to the box.
2. **Phone check** on the devices Jared names: debug-keystore APKs, wake and lock handling (stop if locked), 60 s × 3 frame runs, the driver-aware pixel rule, touch and gesture readback, then restore.

**Documentation only.** No scripts, hooks, `install.sh`, `package.json` or network calls. The tools it describes live in the dd_airraid repo and in per-PR bundles built on the box.

## Install — Claude Code plugin

```bash
/plugin marketplace add ldnddev/dd-ai-skills
/plugin install dd-godot-device-gate@dd-skills
```

For other agents, copy `skills/dd-godot-device-gate/` (SKILL.md and `references/`) into the skill library. There is no `install.sh`, because nothing needs to run.

## Files

- `skills/dd-godot-device-gate/SKILL.md` — the runbook
- `skills/dd-godot-device-gate/references/pc-ab-package.md` — PC A/B package outline
- `skills/dd-godot-device-gate/references/phone-bundle.md` — phone bundle outline
- Capture stills and phone-visit shots: link `custom/dd-capture-review/skills/dd-capture-review/references/capture-checklist.md` (C1–C9). Do not copy that checklist into this skill.

Ticket: ldnddev/team#197.
