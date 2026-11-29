# dd-growth-report

Owner: Leif Oracle. Only Leif Oracle uses this skill; other assistants skip it.

A repeatable performance report for ldnddev.com and client sites (Search Console, GA4, GBP, Ubersuggest). The read-only pull script is written and maintained by Sten Forge. Credentials live outside the repo and are named only; they are read from the environment at run time.

Nothing runs on install. The pull script (`skills/dd-growth-report/scripts/dd_growth_pull.py`) is mode 644 and is not executed by a hook or `install.sh`. There is no `install.sh`.

## Install — Claude Code plugin

```bash
/plugin marketplace add ldnddev/dd-ai-skills
/plugin install dd-growth-report@dd-skills
```

For other agents, copy `skills/dd-growth-report/` (SKILL.md and `scripts/`) into the skill library.

## Files

- `skills/dd-growth-report/SKILL.md` — the report checklist and pull-script spec
- `skills/dd-growth-report/scripts/dd_growth_pull.py` — read-only data pull (mode 644)
- `skills/dd-growth-report/scripts/test_dd_growth_pull.py` — offline mocked tests
- `skills/dd-growth-report/scripts/REQUIREMENTS.md` — operator-environment packages (do not pip-install from this tree)

Ticket: ldnddev/team#199.
