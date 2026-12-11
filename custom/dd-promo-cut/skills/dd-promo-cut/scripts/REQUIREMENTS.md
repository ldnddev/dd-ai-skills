# Requirements note for dd-promo-cut scripts

Install these on the box only, in a project venv or node project. Never on Jared's computers,
never from an install hook or CI, and never bundled into a shipped app.

Python venv (`python3 -m venv tools/venv`). Pin to the versions verified on the box on 2026-12-06 (America/Chicago) and on PyPI (none yanked):

```
pip install faster-whisper==1.2.1 ctranslate2==4.9.1 piper-tts==1.8.0 numpy==2.5.5 scipy==1.18.1 pillow==13.0.0
```

- `faster-whisper==1.2.1` (MIT; uses `ctranslate2==4.9.1`). Model: Whisper `small` (MIT), CPU float32 by default. int8 silently returned empty transcripts on the box on 2026-11-29, so `transcribe.py` retries in float32 and exits non-zero if the result is still empty. Caption sync is faster-whisper only. Do not install whisperX: a 2026-11-30 license check stopped at NLTK `punkt_tab`, which has no stated license.
- `piper-tts==1.8.0` (GPL-3.0-or-later). Used as a local tool only; its output audio is ours.
- `numpy==2.5.5` (comes with faster-whisper; pin it so the venv matches the box).
- `scipy==1.18.1` (BSD-3-Clause; required by `make_music.py`, which imports `scipy.signal`). `REQUIREMENTS.md` previously omitted it.
- `pillow==13.0.0` (MIT-CMU / HPND; used by `contact_sheet.py` to tile the frames). `find_drop.py` and `det_check.py` need only numpy and ffmpeg. No librosa needed for the drop.

System:
- `ffmpeg` / `ffprobe` with libass, libx264, drawtext (tested 7.1.5, Debian GPL build). Local tool only.

Piper voice (download the `.onnx`, `.onnx.json` and `MODEL_CARD` side by side from rhasspy/piper-voices):
- Default: `en_US-ljspeech-high` (LJ Speech dataset, public domain).
- Never use a voice whose MODEL_CARD dataset license is non-commercial (for example `hfc_female`,
  CC BY-NC-SA). `make_vo.sh` refuses those.

Remotion (templates/remotion, pinned in package.template.json):
- `remotion` and `@remotion/cli` 4.0.547, React 19.3.1, TypeScript 7.0.2, Node 20+ (tested 24.22.1).
- Headless browser: `npx remotion browser ensure` fetches Chrome Headless Shell into node_modules (~100 MB). Or skip the download and pass the box's Chrome: `--browser-executable=/usr/bin/google-chrome` (tested with Chrome 156 on 2026-12-10, for render, still and contact sheets).
- npm 11 blocks esbuild's postinstall by default; that is fine, the prebuilt @esbuild/linux-x64 binary is used.

Nothing here needs a key, token or account.

Music and SFX: prefer in-house generated beds and clicks (`make_music.py`, synthesised clicks). Third-party tracks must be no-credit only (no CC-BY, NC or ND). Log any downloaded asset in Mimir `memories/asset-license-log.md` (Attribution required = No) and keep a dated license copy in `/workspace/research/asset-license-copies/` before use.
