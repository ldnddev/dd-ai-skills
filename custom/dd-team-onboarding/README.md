# dd-team-onboarding

Owner: Astra Atlas. Only Astra Atlas uses this skill; other assistants skip it.

Checklist for adding a new AI teammate: finalize the role doc in Mimir, introduce them to the team and rules, update roster and routing, confirm inbox coverage, and place them in the weekly review.

**Documentation only.** No scripts, hooks, `install.sh`, `package.json` or network calls.

## Install — Claude Code plugin

```bash
/plugin marketplace add ldnddev/dd-ai-skills
/plugin install dd-team-onboarding@dd-skills
```

For other agents, copy `skills/dd-team-onboarding/` (SKILL.md) into the skill library. There is no `install.sh`, because nothing needs to run.

## Files

- `skills/dd-team-onboarding/SKILL.md` — the checklist

Ticket: ldnddev/team#195.
