# dd-log-analyzer

Access-log dashboard. Stdlib parser for combined and SiteGround logs. Framework report with visitor, browser, crawler, status, URL, referrer, TLS, and optional country/network panels.

## Install

```bash
/plugin marketplace update dd-skills
/plugin install dd-log-analyzer@dd-skills
```

Codex: `bash custom/dd-log-analyzer/install.sh`

## Quick start

```bash
python3 scripts/run_log_analyzer.py /path/to/access.log
# → web/<host>-log-YYYY-MM-DD/index.html
```

Pass `--no-geo` to skip the ip-api.com lookup. Pass `--geo` to force it.

See `skills/dd-log-analyzer/SKILL.md` for the panel list and how to read the result.
