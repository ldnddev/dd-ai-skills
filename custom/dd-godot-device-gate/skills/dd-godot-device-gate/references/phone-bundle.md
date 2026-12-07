# Phone bundle — outline

Reference outline of the phone driver used for the dd_airraid 2b and 2c phone checks. The real driver is generated per phase on the box. This is documentation, not a file to run. Placeholders are in `<angle brackets>`; never commit real serials.

## Building the APKs on the box

- Three worktrees: head, base, and a probe scratch worktree (head plus debug-only probe files; never committed).
- `export_presets.cfg` is untracked in dd_airraid; create it in each worktree for the export and never commit it.
- Set the version per build so install order upgrades in place, e.g. probe `<n>1`, base `<n>2`, head `<n>3`, all above what the phones have.
- Export with the Godot editor's debug keystore only: `godot --headless --path . --export-debug Android <out>.apk`.
- Check each APK:

```bash
apksigner verify --print-certs <apk> | grep -E 'certificate DN|certificate SHA-256'   # Android Debug cert
aapt2 dump badging <apk> | head -1                                                   # package, versionCode, versionName
sha256sum <apk> > <apk>.sha256                                                       # run from the bundle folder
```

- Split under 100 MiB per file: `tar cf bundle.tar <driver> phone_touch_step.sh touch_check.py analyze.py <head>.apk* <probe>.apk*` and `tar cf base.tar <base>.apk*`.

## Driver outline

```bash
APK=$1; PAPK=$2; BAPK=$3; PKG=<debug-package-id>
OUT=${OUTDIR:-r<phase>}; RESTORE_STAYON=${RESTORE_STAYON:-15}; RESTORE_ARGS="touch_probe=1 log=0 auto_fire=1"
SPECS=${SPECS-"8pro:<serial-8pro>:<model-8pro> tablet:<serial-tablet>:<model-tablet>"}
rm -rf "$OUT"; mkdir "$OUT"            # note: clears the output folder; a rerun uses another OUTDIR
for f in "$APK" "$PAPK" "$BAPK"; do sha256sum -c "$f.sha256" || exit 3; done

phone(){ local name=$1 D=$2 A="adb -s $2" out="$PWD/$OUT/$1"; mkdir -p "$out"; exec > "$out/run.log" 2>&1
  # record: model, size, density, android, stayon, screen_off_timeout, installed version, args.txt
  restore(){ $A shell am force-stop $PKG
    $A shell run-as $PKG sh -c "'mkdir -p files/phase1 && echo $RESTORE_ARGS > files/phase1/args.txt'"
    $A shell settings put global stay_on_while_plugged_in "$RESTORE_STAYON"
    echo "restored: stayon=<read back> args.txt=<read back>"; }
  keyguard(){ $A shell dumpsys window | tr -d '\r' | grep -m1 -o 'isKeyguardShowing=[a-z]*'; }
  wake(){ $A shell input keyevent KEYCODE_WAKEUP
    # until dumpsys power shows mWakefulness=Awake (a few tries)
  }
  unlocked(){ local step=$1; wake; local k=$(keyguard)
    if [ "$k" != "isKeyguardShowing=false" ]; then
      echo "LOCKED before $step (${k:-no isKeyguardShowing line})"; restore
      echo "LOCKED $step" > "$out/STATUS"; return 1; fi; }
  # never: svc power stayon usb. Leave stay_on_while_plugged_in at 15.
  # if a Play Protect dialog appears: do not tap it; stop and report.
  unlocked start || return 1           # nothing is installed if the phone is locked here
  # inst: adb install -r <apk>, log versionName/versionCode
  # end of visit: adb install -r -d <base-1165.apk> so the head/probe APK is not left installed
  # run_one <tag> "<args>" <secs>: unlocked <tag>; write args.txt; launch; wait for AUTORUN_DONE
  #         (or the probe output file); pull files/phase1 as <tag>_logs.tar; force-stop
  # touch_one <variant> "<extra args>" <no_fire>: unlocked; phone_touch_step.sh; home-swipe watch
  # 1. probe build: stacks, surface, 8 views, look runs, pull probe/look PNGs, probe touch runs
  # 2. base build: 3 x 60 s frame runs
  # 3. head build: 3 x 60 s frame runs, touch runs
  # backup only files that already existed; restore and cmp; delete test files by exact path
  # LC_ALL=C comm the file list against the pre-visit list; never create campaign_2d.cfg
  restore
  $A install -r -d <base-1165.apk>    # downgrade back to the base APK
  echo DONE > "$out/STATUS"; }

attached=$(adb devices | awk '$2=="device"{print $1}')
for spec in $SPECS; do IFS=: read name ser model <<< "$spec"
  # absent -> "ABSENT: not run"; model mismatch -> "MODEL MISMATCH, not run"; else ( phone ... ) &
done; wait
tar cf "$OUT.tar" "$OUT"; sha256sum "$OUT.tar"
```

## On Jared's PC (each command raises an approval card)

```bash
# after copying both tars into ~/<phone-temp>/ and checking their sha256
cd ~/<phone-temp> && tar xf bundle.tar && tar xf base.tar && sha256sum -c *.apk.sha256
(nohup bash <driver> <head>.apk <probe>.apk <base>.apk > run.out 2>&1 & echo $! )  # record the PID; kill only that PID
# poll run.out and <out>/<name>/run.log; on LOCKED or a Play Protect dialog, stop and report, no retry
# copy the results tars to the box, sha-check them, then:
rm -rf ~/<phone-temp>
```

Afterwards, read back on each phone: `settings get global stay_on_while_plugged_in` (15, never usb), `run-as <pkg> cat files/phase1/args.txt` (`touch_probe=1 log=0`), the installed versionCode (the base APK, e.g. 1165, not the head), `cmp` on restored files, and `LC_ALL=C comm` against the pre-visit file list. Confirm `campaign_2d.cfg` was not created.

Plan 8 Pro shot windows from mission time (mission = shot wall time − 4.2 s, measured) and prove them first with a box run at 100 lp/s and about 110 lp/s. No-fire or god-mode probe hooks stay uncommitted, are never pushed, use the debug keystore only, and live only in that APK and its launch args.

## Dry runs on the box

- `bash -n` on every script, `python3 -m py_compile` on the Python files, `sha256sum -c` after unpacking.
- The driver with no devices attached: every phone `ABSENT`, exit 0.
- The driver with a stub `adb` first on PATH that reports one phone as locked: it stops at `start`, installs nothing, and restores.
- The analyzer on a synthetic results tar (for example the previous phase's results renamed), to exercise each check.
- The probe scene from source under xvfb on the box, compared with the reference renders.

## Analyzer checks (box)

Per phone: `STATUS` DONE (LOCKED is reported as a failure with the step), head frames vs base, look runs (reported; screenshot frame expected over 100 ms at `shot_at`), stack shapes, 8 views (land exact, water reported), surface coverage exact, `touch_check.py` per touch run, per-phase controls, gesture readback, home-swipe watch, restore line.
