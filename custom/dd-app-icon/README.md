# dd-app-icon

Owner: Vor Loom. Only Vor Loom uses this skill; other assistants skip it.

Produces a new ldnddev app icon in the approved icon system (tile, one muted accent, d_d mark, platform sizes, contact sheet) and hands the package off for install. Design only: install.sh, manifests and Play wiring stay with Sten Forge after Jared approves the art. No generator script in this skill; tooling is described only.

**Documentation only.** No scripts, hooks, `install.sh`, `package.json` or network calls.

## Install — Claude Code plugin

```bash
/plugin marketplace add ldnddev/dd-ai-skills
/plugin install dd-app-icon@dd-skills
```

For other agents, copy `skills/dd-app-icon/` (SKILL.md) into the skill library. There is no `install.sh`, because nothing needs to run.

## Files

- `skills/dd-app-icon/SKILL.md` — the checklist

Ticket: ldnddev/team#200.
