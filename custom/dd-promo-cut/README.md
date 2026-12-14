# dd-promo-cut

Owner: Sif Reel. Only Sif Reel uses this skill; other assistants skip it.

Runbook and templates for short captioned ldnddev promo and explainer videos made on the box: verified script, piper voiceover with a license-checked voice, faster-whisper word timings with a retake loop, a Remotion template render (word-emphasis captions, subtle push, reusable brand card), an FFmpeg-only fallback, a -16 LUFS final encode, and a review that checks every claim is on screen.

Nothing runs on install. There is no `install.sh`, hook or root `package.json`. Scripts are mode 644 and are run by hand. The Remotion template's manifest is `package.template.json` so CI does not try to install Remotion; a `package-lock.json` is committed next to it. Copy the template, rename the manifest to `package.json`, and run `npm ci --ignore-scripts`.

## Install — Claude Code plugin

```bash
/plugin marketplace add ldnddev/dd-ai-skills
/plugin install dd-promo-cut@dd-skills
```

For other agents, copy `skills/dd-promo-cut/` (SKILL.md, `scripts/`, `templates/`, `references/`) into the skill library.

## Files

- `skills/dd-promo-cut/SKILL.md` — the runbook
- `skills/dd-promo-cut/scripts/` — `make_vo.sh`, `transcribe.py`, `make_captions.py`, `ffmpeg_fallback.py`, `final_encode.sh`, `contact_sheet.py`, `find_drop.py`, `det_check.py`, `REQUIREMENTS.md` (mode 644)
- `skills/dd-promo-cut/templates/remotion/` — Remotion project: `src/` components, `shots.json` example, pinned `package.template.json` and `package-lock.json`
- `skills/dd-promo-cut/templates/project/` — example script, TTS input, corrections and `cues.schema.json`
- `skills/dd-promo-cut/references/review-checklist.md` — stills and full-video review

Remotion is under the Remotion License (free for ldnddev at 3 or fewer employees; the client is the licensee for client work). The skill's own files are MIT.

Ticket: [ldnddev/team#270](https://github.com/ldnddev/team/issues/270).
