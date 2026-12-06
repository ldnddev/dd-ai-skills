---
name: dd-godot-device-gate
owner: Sten Forge
description: Only Sten Forge uses this skill; other assistants skip it. Runbook for the dd_airraid (Godot 4.7) perf and device gate that a PR must pass before it is marked ready for Jared - the live A/B frame check on Jared's PC against the last merged build (temp folder, repo read-only, live-display shim, frame_gate.py --ab, pass rules, cleanup) and the Android phone check (debug-keystore APKs, wake and lock handling, 60 s frame runs, driver-aware pixel rule, touch and gesture readback, restore). Use when preparing, running or judging a dd_airraid frame A/B or phone check, or when a box A/B is too noisy to settle. Documentation only, no scripts.
license: MIT
metadata:
    author: Sten Forge (ldnddev.com)
    version: 1.0.1
---

# dd-godot-device-gate — dd_airraid perf and device gate

Only Sten Forge uses this skill; other assistants skip it.

## Purpose

Every dd_airraid rebuild PR (the 2D sprite-stack rebuild, Godot 4.7) passes two gates before it is marked ready for review:

1. **Live frame A/B on Jared's PC**: the PR head against the last merged build, on his real display. This decides the 10% call.
2. **Phone check** on the devices Jared names: frames, pixels, touch and gesture readback, on debug-keystore builds.

This skill is the runbook for both, generalized from Phases 2b and 2c. It is documentation only: the scripts live in the dd_airraid repo (`tests/frame_gate.py`, `tests/stack_verify.py`, `tools/touch_check.py`) and in per-PR bundles built on the box. Nothing here runs on install.

It does not replace `godot-gdscript-headless-testing` (headless unit tests and CI) or `godot-export` (export setup). It starts where those end: a green CI build that still has to prove itself on real hardware.

## When to use

- A dd_airraid PR is functionally done, CI is green, and the box A/B is in.
- Jared says go for the PC check, the phone check, or both, and names the devices.
- A box A/B result is near or over 10% and you need to decide whether it is real.
- A phone run came back with a lock, a frame over 100 ms, or a pixel diff, and you need to judge it.
- Phone-visit or design-review stills need a capture check: use the linked `dd-capture-review` checklist (C1–C9); do not copy it into this skill.

## Hard rules

- **Every command on Jared's PC raises an approval card.** Target only the machine Jared's go names (confirm with `ListMachines` and `adb devices`). Never use another machine. Batch steps so he sees few cards.
- **Temp folder only.** Work in `~/<gate-temp>/` on his PC. Treat his checkout (`~/Projects/dd_airraid`) as read-only: record branch, SHA and a clean `git status` before and after, and report both.
- **Logs stay on the box and his PC.** Never upload logs, screenshots or results anywhere public. Remove the temp folders afterwards.
- **Debug keystore only.** Phone builds use the Godot editor's debug keystore (`--export-debug`). Never touch release keystores, the Play service account, or any `*_KEYSTORE_*`/`*_TOKEN` values, and never print them.
- **Change nothing on the devices beyond the test.** Record each setting you touch, and restore it.
- **Locked means stop.** If a phone shows the lock screen, stop that phone, restore it and report. Never try to unlock it, never retry blind, never work around it.
- **Report either way**, with numbers. For any failure or slowdown, include a proposed fix. Only Jared merges.
- **Wait with the agent's await tool, not `sleep` in the shell.** Long runs go in the background (`nohup … &`) and are polled.
- No device serials, hostnames or account values in anything committed or public. Use placeholders such as `<serial-8pro>`.

## Part 1 — Live A/B on Jared's PC

### Why the PC decides

The box (shared, software-rendered under xvfb) is too noisy to settle a 10% call. In 2c the box showed load averages up to 37, freezes of 6–18 s, and the *base* build alone swinging 12–15% between sessions. The same commits on Jared's PC came in at ×0.999–×1.023. Treat a box A/B as advisory: it catches gross regressions (draw-call jumps, node growth, stalls); the PC run decides the 10% rule.

### Package (built on the box, under 100 MiB)

The file copy to and from his PC is limited to 100 MiB per file. One tar holds:

| File | What |
|---|---|
| `dd_airraid-gate.bundle` | `git bundle create … <pr-branch> ^<his-main-sha>`. It carries only what his clone lacks; its prerequisite must be an ancestor of his main. |
| `godot.tar.xz` | The pinned Godot editor (same version as CI). Used only if `godot` on his PATH is not that version. |
| `run_gate_jared.sh` | The run script (outline in `references/pc-ab-package.md`). |
| `shim/xvfb-run` | Live-display shim (below). |

Record the tar's size and sha256; check the sha256 again after the copy.

### What the run script does

1. `set -u`, everything under `D=$HOME/<gate-temp>`. Set `XDG_DATA_HOME`, `XDG_CONFIG_HOME` and `XDG_CACHE_HOME` under `$D/xdg`, so Godot's user data (frame TSVs) never lands in his home.
2. **Before check:** log his repo's branch, SHA and `git status -sb`. `SRC_OK` when it is the expected main SHA; otherwise `SRC_NOT_AT_<sha>` (the run can continue because the repo is only read, but report it).
3. Godot: use PATH `godot` if it reports the pinned version; else unpack the bundled archive (fall back to Python `tarfile` if `xz` is missing); else stop with `GODOT_MISSING`.
4. `git clone --no-hardlinks` his repo into `$D/repo` (his checkout is only read), `git bundle verify` (stop with `BUNDLE_PREREQ_MISSING` if the prerequisite is absent), fetch the bundle ref, check it out, and stop with `HEAD_MISMATCH` unless HEAD is the PR head.
5. Three editor import passes (`--headless --import`), so first-run imports do not land in the timed rounds.
6. `LIVE_DISPLAY=1`: put `$D/shim` first on PATH and run `python3 tests/frame_gate.py --ab <base-sha> --rounds 3 --seconds 30 --json $D/logs/ab.json`.
7. **After check:** his repo is unchanged (`SRC_UNCHANGED`), else say so loudly.
8. Tar the logs (`run.log`, import logs, JSON, summary TSVs) to `$D/logs.tgz` and print `GATE_DONE ab=<rc>`.
9. A `cleanup` argument removes `$D` and the A/B base worktree (`/tmp/frame-gate-ab-base-<sha8>`) and prints his repo's HEAD.

### The live-display shim

`frame_gate.py` launches each round through `xvfb-run`. On Jared's Wayland desktop we want the real display, so the package ships a tiny `xvfb-run` that drops xvfb's own options (`-a`, `-s …`, `--server-args=…`) and `exec`s the remaining command on the current display. It is only on PATH inside the run script. It needs `WAYLAND_DISPLAY`/`DISPLAY` from his session; log both at the start.

### Pass rules (per scenario, medians of 3 rounds)

| Rule | Bar |
|---|---|
| Head p99 | ≤ 33 ms |
| Head p99 and avg vs base | ≤ 110% |
| Frames over 100 ms | none that only the head has |
| Freezes | no frame ≥ 1 s |
| Node growth after warm-up | 0 in every head run |

`frame_gate.py` prints `FRAME_GATE_AB_OK` or the failing check. Report each scenario's avg and p99 ratio, the worst head frame and the draw counts (base → head). A draw-count rise is expected when a PR adds visible layers; say what added them.

### Commands (in order)

1. Copy the tar from the box to `~/<gate-temp>/` on his PC; check the sha256.
2. `cd ~/<gate-temp> && tar xf <gate>.tar && (LIVE_DISPLAY=1 nohup bash ./run_gate_jared.sh > run.out 2>&1 &)`
3. Poll `run.out` for `GATE_DONE` (about 13 minutes for 4 scenarios × 3 rounds × 2 builds).
4. Copy `logs.tgz` back to the box; check the sha256 on both ends.
5. `bash ~/<gate-temp>/run_gate_jared.sh cleanup` and confirm the temp folder and the A/B worktree are gone, and that his repo is unchanged.

Dry-run the whole package on the box first, in a fake `HOME` holding a clone of his main, with short overrides (`AB_ROUNDS=2 AB_SECONDS=5`) and the `cleanup` mode.

## Part 2 — Phone check

### Bundle

- **Three debug-keystore APKs:**
  - **probe**: the head plus a debug-only probe scene and log lines (stack, surface and view captures, extra input-probe lines). Never committed; built from a scratch worktree.
  - **base**: the last merged build, for reference frames.
  - **head**: the PR head. Installed last, so it stays on the phone for Jared's playtest.
- **versionCode ordering** follows install order (probe < base < head, all above anything already installed), so each `adb install -r` upgrades in place. Never uninstall: that wipes app data and settings.
- Verify the signer with `apksigner verify --print-certs`: it must be the debug certificate, the same one as earlier phases.
- A `.sha256` file for each APK; the run script checks them before touching a device.
- **Split tars under 100 MiB.** Three ~42 MB APKs do not fit one copy, so ship e.g. `bundle.tar` (scripts + head + probe) and `base.tar` (base APK). Both unpack into the same folder.
- Scripts: `run_<phase>.sh` (driver), `phone_touch_step.sh` (drives one touch run), `touch_check.py` (from the repo), `analyze_<phase>.py` (runs on the box afterwards).

### Device selection

The driver takes `SPECS="<name>:<serial>:<model> …"` for the phones Jared named. A phone that is absent is skipped. A model mismatch is skipped. Any other attached device is never addressed. Phones run in parallel, each logging to `<out>/<name>/run.log`.

### Wake and lock handling (before every step)

1. Record `stay_on_while_plugged_in`, `screen_off_timeout`, the installed version and the app's `args.txt`.
2. `svc power stayon usb`, then `input keyevent KEYCODE_WAKEUP` (repeat until `dumpsys power` shows `mWakefulness=Awake`).
3. Read `dumpsys window` → it must show `isKeyguardShowing=false`. Anything else (`true`, or no such line) → `LOCKED before <step>`: restore, write `STATUS LOCKED <step>`, stop that phone. Nothing is installed if the first check fails.
4. Repeat 2–3 before every run and touch step.

If a phone was locked at the first try and Jared then unlocks it, run **only that phone** again (`SPECS` with just it) into a **separate output folder** (the driver clears its output folder at start, which would wipe the other phone's run). Report that the first attempt was marked LOCKED.

### Steps per phone

1. **Probe build:** stack captures, surface captures, the 8 view goldens, then the look runs (a scripted sortie with one screenshot each), then touch runs on the probe (FIRE hold, auto-fire with no FIRE touch, and any per-phase control, e.g. BOMB with `bombs=1` to reach 0).
2. **Base build:** 3 × 60 s scripted frame runs (reference).
3. **Head build:** the same 3 × 60 s frame runs, then touch runs (default and `auto_fire=1`).
4. **Restore:** force-stop, write `args.txt` back to `touch_probe=1 log=0 auto_fire=1`, set `stay_on_while_plugged_in` back to `15`, and log before and after values. The head build stays installed.
5. Tar the results (`r<phase>.tar`), print its sha256 and per-phone `STATUS`.

Then copy the results tar to the box, remove the temp folder on his PC, and run the analyzer on the box.

### Pass rules

- **Frames (head, 60 s × 3):** 0 live frames over 100 ms, no frame ≥ 1 s, `AUTORUN_DONE`, node growth 0, nothing created after warm-up, p99 ≤ 33 ms. Report p99 vs the base build on the same phone.
- **Pixels (driver-aware rule):**
  - Stacks: shapes exact (`tests/stack_verify.py <dir> --shapes-only`, e.g. 30 stacks × 32 headings).
  - Views: land pixels exact more than 4 px from water; water pixels are reported only (water shading differs between GPU drivers).
  - Surface stacks: coverage exact against a box render of the same probe scene; colour differences reported only.
- **Touch:** `tools/touch_check.py check <touch_log.tsv>` passes for every control in the layout (ROLL, LOOP, stick drags, FIRE hold, auto-fire, and each phase's new controls). In the auto-fire run with no FIRE touch, the `fire:fire` miss is expected.
- **Per-phase controls** (2c BOMB as the example): one `bomb_dropped` per tap, the count goes down from the `bombs=N` start, and the badge shows the new count right after the drop (0 when empty).
- **Gesture exclusion:** status `android`, rects set and read back equal to the layout's count (3 in Phase 2).
- **Home-swipe watch:** 0 samples where the focused window was not the game during touch runs.
- **Restore line** shows stayon 15 and the restored `args.txt`.

## Known artifacts (not failures, but always reported)

- **Screenshot look runs:** the frame that saves the screenshot (`get_viewport().get_texture().get_image().save_png()`, synchronous) lands at exactly `shot_at` and can exceed 100 ms (2b: 229 ms; 2c: 100–117 ms). The first warm-up frames can too. Only the 60 s frame runs, which take no screenshot, carry the 100 ms bar. Confirm by checking that the spike's elapsed time equals `shot_at`.
- **Badge rising back after a drop:** the debug sortie restarts in place after the player dies and resets bombs to `bombs=N`. Judge the badge right after the drop, not at the end of the run.
- **GPU `floor()` at quarter turns:** phone GPUs and the box's software renderer round exact multiples of π/2 differently, so a building at exactly 90° can be off by one texel row. Test and render references at the angles the game uses (0 and π/2 ± 0.13 rad), not at exact quarter turns.
- **Idle effect pools:** an empty but visible MultiMesh still costs a draw. Hide idle pools; a draw-count jump with nothing on screen usually means one was left visible.

## Reporting

Report straight away, pass or fail:

- A/B: per scenario avg and p99 ratio, worst head frame, draws, and the verdict line.
- Per phone: frame p99 (and vs base), frames over 100 ms, touch x/y, per-phase control results, gesture readback, pixels, and any LOCKED status.
- Cleanup: his repo before and after, temp folders removed, device settings restored, which build is left installed.
- Where the logs are on the box.

If every gate passes, mark the PR ready for review (no merge), with the numbers in the PR body. If anything fails, leave it as a draft and propose a fix.

## Capture checklist (link, do not copy)

This skill does not carry its own capture or screenshot checklist. Visual captures and stills (phone-visit shots, design-review stills, and look-run screenshots used for judgment) are checked against `dd-capture-review`:

`custom/dd-capture-review/skills/dd-capture-review/references/capture-checklist.md`

Use the stable IDs C1–C9. For example: see dd-capture-review C4, subject in frame. If the checklist changes, only that file changes.

This does not replace the gate rules in this skill (frames, pixels, touch, restore). Those thresholds stay here.

## References

- `references/pc-ab-package.md` — outline of the PC A/B run script and shim.
- `references/phone-bundle.md` — outline of the phone driver, the lock check and the restore.
- `custom/dd-capture-review/skills/dd-capture-review/references/capture-checklist.md` — capture checklist (C1–C9). Link it; do not copy it.
