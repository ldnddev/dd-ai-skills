---
name: dd-promo-cut
owner: Sif Reel
description: Only Sif Reel uses this skill; other assistants skip it. Runbook for a short captioned ldnddev promo or explainer (15-60 s, 16:9 by default) built on the box from existing screenshots and a verified script - plan and claims check, piper voiceover with a license-checked voice, faster-whisper word timings with a retake loop and name corrections, Remotion template render with word-emphasis captions, FFmpeg final encode at -16 LUFS, an FFmpeg-only fallback, and still plus full-video review. Use when making or revising an ldnddev app promo, trailer or captioned explainer video.
license: MIT
metadata:
    author: Sif Reel (ldnddev.com)
    version: 1.0.0
---

# dd-promo-cut

Only Sif Reel uses this skill; other assistants skip it.

A repeatable way to turn approved app assets and a short script into a clean, captioned video. Proven on the launcher app promo trial (2026-11-29): about 10 minutes from install to two finished cuts. Version 1.0.0 (updated 2026-12-06).

Box only. Install and render on the box, never on Jared's computers. Nothing is posted, uploaded or sent without Jared's own approval.

## Files

- `scripts/make_vo.sh`: piper voiceover, refuses non-commercial voices, masters to -16 LUFS 48 kHz.
- `scripts/transcribe.py`: faster-whisper word timestamps (ffmpeg decode, PyAV workaround).
- `scripts/make_captions.py`: name corrections, script alignment, SRT/VTT/cues.json, CHECK list.
- `scripts/ffmpeg_fallback.py`: FFmpeg-only cut from the same shots.json and captions.
- `scripts/final_encode.sh`: H.264 High yuv420p + AAC, -16 LUFS, prints loudness.
- `scripts/REQUIREMENTS.md`: versions and licenses. Scripts are mode 644; run them with `bash` or `python`.
- `templates/remotion/`: Remotion project (components, pinned `package.template.json` and `package-lock.json`, `src/shots.json` example).
- `templates/project/`: example script, TTS input, corrections and the cues schema.
- `references/review-checklist.md`: still and full-video review.

## 1. Plan

1. Write down purpose, audience, length (15-30 s promo, up to 60 s explainer) and frame (16:9 1920x1080 unless the brief says otherwise).
2. Collect existing, approved assets only: store screenshots, feature graphic, icon, site screenshots. Prefer sets that are already blurred for privacy.
3. Claims check. Every line of the script must be backed by the README, store copy, site or code. No performance claims, no customer results, no unbuilt features, no "free" unless verified. Follow the app's own wording rules (for the launcher app: "Games (Pairs and Chimp)", never "memory games").
4. Map each line to a shot that shows it. If a line has no existing asset, list it as a blocked shot in the report and rewrite or drop the line. Never fake a screen or generate UI.
5. Script: casual, friendly, professional, few em-dashes. Keep `script.txt` (display spelling) and `tts-input.txt` (phonetic: "D D Launcher", "L D N D dev").

Project layout: `/workspace/video/<project>/` with `assets/`, `work/`, `remotion/`, `frames/`, `logs/times.txt`. Never name a folder you want kept `build`, `dist` or `out` (Remotion's `out/` is fine for the raw render; copy the final up a level).

## 2. Voice

`bash scripts/make_vo.sh <voice.onnx> tts-input.txt work 1.05`

- Default voice `en_US-ljspeech-high` (public domain). Keep its MODEL_CARD next to the `.onnx`; the script reads it and stops on any non-commercial license.
- `length_scale` 1.05 made short words ("apps", "build") come out clearly. Output: `work/vo.wav`, 0.6 s lead-in, 2.6 s tail for the end card.

## 3. Music and SFX

Licenses: no-credit only (Jared, 2026-12-03). Prefer beds and clicks generated in-house in code (`scripts/make_music.py` synthesises a 120 BPM bed from sine waves and noise, no samples; clicks are synthesised in code). In-house beds and clicks do not need a license-log row.

A third-party track is allowed only if it needs no attribution: no CC-BY, no NC, no ND, and no other credit clause. Allowed examples: CC0, the Pixabay Content License (skip tracks that are Content ID-flagged), and the Tallbeard CC0 Music Loop Bundle. Test any third-party track as an unlisted or private upload before a public post.

Before using a downloaded asset:

1. Log it in Mimir `memories/asset-license-log.md` with Attribution required set to No. If that column would be Yes, do not use the asset and do not add it.
2. Save a dated copy of the license page in `/workspace/research/asset-license-copies/`.

Do both before the asset is used. Re-check the license page before a release.

## 4. Whisper check (faster-whisper only)

Caption sync uses faster-whisper only. A whisperX trial was stopped at the license check (2026-11-30): NLTK `punkt_tab` has no stated license (it was trained on the Penn Treebank Wall Street Journal corpus, licensed through the LDC). Do not install, patch or otherwise integrate whisperX unless Jared reopens that.

1. `python scripts/transcribe.py work/vo.wav small > work/whisper.json` (float32 default; about 5-15 s on CPU per 30 s of audio). An empty result exits non-zero: do not continue to captions.
2. `python scripts/make_captions.py work/whisper.json script.txt corrections.json . [--max-line 46]`
   - Cues are one per script sentence; a sentence longer than two lines splits at the comma nearest its middle.
   - A multi-word name correction ("Try Growth") is written as separate words sharing the heard span.
   - TTS-only respellings ("Ackmee" for Acme, "P D F") go in `tts-input.txt`; captions always use `script.txt`.
3. Read `caption-check.txt`. FIXES lists name corrections and restored script punctuation. CHECK lists words that still differ.
   - A CHECK word usually means the voice mispronounced it ("apps" heard as "acts"). Rephrase or slow that line, regenerate the VO, and re-run. Do not hand-edit captions to hide it.
   - Numbers written as words in the script may come back as digits ("23"); that is acceptable, say so in the report.
4. `corrections.json` holds product names only: `{"write": "ldnddev", "heard": ["LD and D Dev", ...]}`. Add each new mishearing you see.

Outputs: `captions.srt`, `captions.vtt`, `cues.json` (schema in `templates/project/cues.schema.json`).

## 5. Remotion render (preferred)

1. Copy `templates/remotion/` to `<project>/remotion/`, rename `package.template.json` to `package.json` (keep the committed `package-lock.json`), run `npm ci --ignore-scripts --no-fund --no-audit` and `npx remotion browser ensure`. If you must install without the lockfile, use `npm i --ignore-scripts --save-exact --no-fund --no-audit`.
2. Put screenshots, icon, `vo.wav` and two local font files in `public/`. Copy `cues.json` into `src/`.
3. Edit `src/shots.json`: one entry per shot with its `start` (cut points just before each VO line), `kind` (`phones`, `image`, `text`, `brand`) and assets. Use `theme` for the app's own palette (Tokyo Night by default).
4. `npm run check`, then `npm run still` and look at it, then `npm run render`.

What the template gives you: 0.4 s crossfades centred on the cuts, a very slow push (1.0 to 1.03 on phones, 1.015 on images, sine easing, no springs), current-word caption emphasis (white versus a dimmer solid grey), a reusable brand card (icon, title, subtitle, optional `cta` line), centred above the caption zone, and a short end fade.

End timing: set `total` to about 1.0 s after the last spoken word. Find it with `ffmpeg -ss <near end> -i work/vo.wav -af silencedetect=n=-45dB:d=0.3 -f null -`, not the Whisper word end, which runs early. Keep `endFade` at 0.6. The last caption holds until the end and fades with the card, so the final spoken line is always captioned. Never leave seconds of VO tail silence on a static card.

For a light-theme app set `"captions": {"style": "bar", "bar": "#1f2328"}` in shots.json: an opaque dark bar with square corners behind the captions. Keep screenshots above y=820 so the bar never covers them. The default is the text outline, which suits dark themes.

## 6. FFmpeg fallback

When Node or the headless browser is unavailable, or for a quick one-off:

`python scripts/ffmpeg_fallback.py remotion/src/shots.json captions.srt remotion/public work/vo.wav work/ff-raw.mp4`

Same shots and captions, static shots (FFmpeg's zoompan jitters), captions burned with libass.

## 7. Final encode

`bash scripts/final_encode.sh <raw.mp4> work/vo.wav <project>/<name>-v1.mp4 <duration>`

Always run it, for Remotion and FFmpeg cuts alike: it muxes the mastered VO, normalises to -16 LUFS (TP -1.5) and prints duration, codecs and loudness. Keep earlier versions; new fixes go to `-v2`, `-v3`.

## 8. Review

Follow `references/review-checklist.md`: look at 3-4 stills yourself, then watch the whole video and check that every spoken claim is visible on screen while it is said and that caption text and punctuation match the script.

## 9. Report

To Astra: file path and duration, app and why, script and final caption text, assets and their sources, blocked shots, tool versions, what worked or broke, times per step (CT), and decisions that need Jared, with options and a recommendation. Lasting learnings go to Revna for the Sunday vault update.

## Style rules

- Captions on every video.
- Clean and minimal: the app's own theme or Tokyo Night, thin square borders, mono for product type, sans for captions.
- Simple cuts or crossfades and a very subtle push only. No flashy effects, no glass or transparency effects, no heavy rounded corners, no bouncy springs, no karaoke color pops, no brutalism.
- No GSAP.
- Call the business "ldnddev".

## License notes

- Remotion: free for ldnddev under the Remotion License (individuals and companies with 3 or fewer employees). Do not resell or relicense a modified Remotion. For client work the client is the licensee and needs their own license if they do not qualify.
- FFmpeg: fine as a local tool on the box. Never bundle FFmpeg into a shipped app.
- Whisper and faster-whisper: MIT. Caption sync is faster-whisper only; whisperX is excluded (NLTK `punkt_tab` has no stated license).
- Piper: GPL, used locally as a tool. Voices: public-domain or commercially licensed datasets only. Never use a non-commercial voice, music bed or model.
- Music and SFX: no-credit only. Prefer in-house generated beds and clicks. Third-party tracks must need no attribution (no CC-BY, NC or ND). Log downloaded assets before use (see Music and SFX).
- Fonts: local OFL files (for example JetBrains Mono, Inter).

## Up-tempo promo cut (motion kit)

For a promo rather than a walkthrough, use `templates/remotion/src/motion.tsx` (proven on ProjectScope v4, 2026-11-29):
- `KineticLines`: word-by-word mask slides timed from VO words; `Bar`: solid shape that grows from an edge; `Wipe`: full-frame solid wipe centred on a cut; `Push`: eased horizontal push.
- `BrowserFrame`: thin flat chrome (no URL text, radius 4 px), eased camera keyframes `{at, cx, cy, z}` clamped to the crop, accent `box`/`underline` callouts in image pixels, `maxScale` cap for legibility.
- `snap()` + `wordAt()`: every cut is a VO word time snapped to the music beat grid, so a new VO only needs a new cues.json.
- `CaptionBar`: solid bar; `hide` the cue indexes already on screen as kinetic type.
Music: prefer the in-house bed from `scripts/make_music.py` (no samples); `scripts/mix_music.sh` ducks it ~10 dB under the VO before `final_encode.sh`. Check beats with librosa (`beat_track(start_bpm=120)`). Any third-party bed must follow the Music and SFX rules above.
Easing is bezier only (no overshoot). No blur-as-style, glass, transparency, glow, shake or 3D.

Motion timing reference (written only): LottieFiles `motion-design-skill` at commit `d77a9fc` (MIT). For polish, use its Corporate archetype: cursor hops about 390-535 ms with ease-out `(0.2, 0, 0, 1)`, a 3% click press, icons in short waves, and scene transitions 300 ms out and 400 ms in. Read it as markdown. Do not run its scripts, do not npm-install it, and decline any LottieFiles Creator MCP or hosted export it suggests.
