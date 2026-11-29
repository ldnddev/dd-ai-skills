# dd-research-brief

Owner: Runa Lens. Only Runa Lens uses this skill; other assistants skip it.

Template and checklist for research reports and fact-checks. Each claim is labeled verified, credible, or unconfirmed, with sources and confidence levels. A short claim-check mode covers finished drafts. The optional URL-404 helper is described only and is not part of v0.1.

**Documentation only.** No scripts, hooks, `install.sh`, `package.json` or network calls.

## Install — Claude Code plugin

```bash
/plugin marketplace add ldnddev/dd-ai-skills
/plugin install dd-research-brief@dd-skills
```

For other agents, copy `skills/dd-research-brief/` (SKILL.md) into the skill library. There is no `install.sh`, because nothing needs to run.

## Files

- `skills/dd-research-brief/SKILL.md` — the checklist

Ticket: ldnddev/team#196.
