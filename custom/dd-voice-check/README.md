# dd-voice-check

Owner: Freyja Quill. Only Freyja Quill uses this skill; other assistants skip it.

Review pass for ldnddev copy that is about to leave the team. Checks content rules, unsupported claims, and voice, then suggests rewrites. Review only; it never publishes, sends, or edits the source. It reads only the Mimir files and the draft under review.

**Documentation only.** No scripts, hooks, `install.sh`, `package.json` or network calls.

## Install — Claude Code plugin

```bash
/plugin marketplace add ldnddev/dd-ai-skills
/plugin install dd-voice-check@dd-skills
```

For other agents, copy `skills/dd-voice-check/` (SKILL.md) into the skill library. There is no `install.sh`, because nothing needs to run.

## Files

- `skills/dd-voice-check/SKILL.md` — the checklist

Ticket: ldnddev/team#198.
