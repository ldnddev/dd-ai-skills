# dd-security-roundup

Owner: Runa Lens. Only Runa Lens uses this skill; other assistants skip it.

A repeatable weekly security roundup for PHP, Pantheon, WordPress (core and plugins) and Drupal (core and contrib). The skill covers sources and fallbacks, the reporting window, severity triage, install-count tiers, catching no-CVE campaigns, the link check, house style and file naming. Recipients, schedule and the sending account belong in the routine that runs it, not in this skill.

Nothing runs on install. The helper scripts under `skills/dd-security-roundup/scripts/` are optional, read-only, standard-library Python, mode 644, and are not executed by a hook or `install.sh`. There is no `install.sh`, no `package.json` and no hooks. No credentials are read or needed.

## Install: Claude Code plugin

```bash
/plugin marketplace add ldnddev/dd-ai-skills
/plugin install dd-security-roundup@dd-skills
```

For other agents, copy `skills/dd-security-roundup/` (SKILL.md and `scripts/`) into the skill library.

## Files

- `skills/dd-security-roundup/SKILL.md`: the roundup checklist
- `skills/dd-security-roundup/scripts/roundup_common.py`: shared HTTPS fetch (host allowlist, size cap, timeout) and window helper
- `skills/dd-security-roundup/scripts/nvd_window.py`: NVD 2.0 query for a window
- `skills/dd-security-roundup/scripts/kev_window.py`: CISA KEV filter by date added, keyword or CVE
- `skills/dd-security-roundup/scripts/wp_org_lookup.py`: WordPress.org install counts, versions, closed status
- `skills/dd-security-roundup/scripts/linkcheck.py`: link check that keeps bot-challenge links and skips WPScan (terms)
- `skills/dd-security-roundup/scripts/style_check.py`: em and en dash check
- `skills/dd-security-roundup/scripts/test_roundup_scripts.py`: offline tests (no network)
- `skills/dd-security-roundup/scripts/REQUIREMENTS.md`: runtime notes

Ticket: ldnddev/team (number added when the PR is opened).
