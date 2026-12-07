# PC A/B package — outline

Reference outline of the run script and shim used for the dd_airraid 2b and 2c gates. The real script is generated per PR on the box with that PR's SHAs. This is documentation, not a file to run. Placeholders are in `<angle brackets>`.

On dd-2: confirm AC first; switch to the performance profile and restore balanced afterwards; keep the display awake only through `systemd-inhibit --what=idle:sleep` (record that PID and kill only by PID); copy `logs.tgz` back to the box and sha-check it, then run `cleanup` so the temp folder and `/tmp/frame-gate-ab-base-<sha8>` are gone. The box `frame_gate` absolute p99 is advisory under box load; the dd-2 A/B decides.

## Building the package on the box

```bash
# in a worktree at the PR head, with the PR branch checked out locally as gate-local
git bundle create dd_airraid-gate.bundle gate-local ^<his-main-sha>
git bundle verify dd_airraid-gate.bundle          # note the prerequisite; it must be an ancestor of his main
tar cf <gate>.tar dd_airraid-gate.bundle godot.tar.xz run_gate_jared.sh shim/xvfb-run
stat -c %s <gate>.tar                              # must be under 100 MiB (104857600 bytes)
sha256sum <gate>.tar
```

## Shim: `shim/xvfb-run`

```bash
#!/bin/bash
# Drop xvfb-run's own options and run the command on the live display.
while [ $# -gt 0 ]; do case "$1" in
  -s|-n|-f|-e|-p|--server-args|--server-num|--auth-file|--error-file) shift 2;;
  --) shift; break;; -*) shift;; *) break;; esac; done
exec "$@"
```

## Run script outline: `run_gate_jared.sh`

```bash
#!/bin/bash
# A/B ONLY: no --record, no baseline reset, no push. Nothing outside $D except frame_gate's own
# /tmp/frame-gate-ab-base-<sha8> worktree (removed by frame_gate, and by cleanup).
# Start this script under systemd-inhibit (idle:sleep, mode=block). Kill by that PID only.
# Log power profile and AC at the start; the operator restores balanced after cleanup.
set -u
D="$HOME/<gate-temp>"; R="$D/repo"; L="$D/logs"; SRC="$HOME/Projects/dd_airraid"
HEAD_SHA=<pr-head-full-sha>; BASE=<last-merged-sha>; MAIN=<his-main-sha>
if [ "${1:-}" = cleanup ]; then
  git -C "$SRC" rev-parse HEAD; git -C "$SRC" status -sb | head -3
  rm -rf "/tmp/frame-gate-ab-base-<sha8>"
  case "$D" in "$HOME"/<gate-temp>) rm -rf "$D";; esac      # guard: only ever this folder
  ls -d "$D" 2>/dev/null || echo "CLEANUP_DONE $(date)"; exit 0
fi
mkdir -p "$L"; exec > >(tee -a "$L/run.log") 2>&1
export XDG_DATA_HOME="$D/xdg/data" XDG_CONFIG_HOME="$D/xdg/config" XDG_CACHE_HOME="$D/xdg/cache"
if [ "${LIVE_DISPLAY:-0}" = 1 ]; then
  export PATH="$D/shim:$PATH"
  # WAYLAND_DISPLAY / DISPLAY come from his session; log them
fi
# before check: SRC branch, SHA, status -> SRC_OK or SRC_NOT_AT_<sha>
# godot: PATH godot if it is the pinned version, else unpack godot.tar.xz (python tarfile if no xz),
#        else GODOT_MISSING
git clone -q --no-hardlinks "$SRC" "$R"; cd "$R"
git bundle verify "$D/dd_airraid-gate.bundle" || { echo BUNDLE_PREREQ_MISSING; exit 3; }
git fetch -q "$D/dd_airraid-gate.bundle" gate-local:gate-local && git checkout -q -f gate-local
[ "$(git rev-parse HEAD)" = "$HEAD_SHA" ] || { echo HEAD_MISMATCH; exit 3; }
for i in 1 2 3; do "$G" --headless --path . --import >"$L/import$i.log" 2>&1; done
python3 tests/frame_gate.py --godot "$G" --ab "$BASE" --rounds "${AB_ROUNDS:-3}" \
  --seconds "${AB_SECONDS:-30}" --json "$L/ab.json"; AB=$?
# copy the summary TSVs from $XDG_DATA_HOME/godot/app_userdata/<app>/phase1/ into $L
# after check: SRC unchanged -> SRC_UNCHANGED, else SRC_CHANGED
tar czf "$D/logs.tgz" -C "$D" logs
echo "GATE_DONE ab=$AB"
```

`AB_ROUNDS` / `AB_SECONDS` exist only for the box dry run. The real run uses 3 × 30 s.

## Box dry run

```bash
FH=/tmp/fakehome; git clone -q <repo-url-or-path> "$FH/Projects/dd_airraid"   # at his main SHA
mkdir -p "$FH/<gate-temp>" && tar xf <gate>.tar -C "$FH/<gate-temp>"
cd "$FH/<gate-temp>" && HOME="$FH" AB_ROUNDS=2 AB_SECONDS=5 bash ./run_gate_jared.sh
HOME="$FH" bash ./run_gate_jared.sh cleanup
```

Expect `FRAME_GATE_AB_OK` (or an honest failure), `SRC_UNCHANGED`, `GATE_DONE`, and `CLEANUP_DONE`.

## Reading the JSON

`ab.json` → `scenarios.<name>` has `base_median`, `head_median`, `base_runs[]`, `head_runs[]` (avg, p99, max, over100, box_freezes, max_draws, node_growth, created_after_warm) and `checks` (each rule → true/false). `verdict` is `OK` or the failing rule.
