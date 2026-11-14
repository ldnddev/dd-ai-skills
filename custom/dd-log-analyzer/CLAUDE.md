# CLAUDE.md — dd-log-analyzer

## Purpose

Parse access logs the user already has into an ldnddev Framework dashboard: visitors, browsers vs crawlers, status, URLs, referrers, TLS, and optional country/network.

## Layout

```
dd-log-analyzer/
├── skills/dd-log-analyzer/SKILL.md
├── scripts/run_log_analyzer.py
├── scripts/parse_log.py
├── scripts/generate_dashboard.py
├── scripts/test_log_analyzer.py
└── templates/   # dashboard.html + brand.json
```

## Invariants

- Stdlib only
- Default output: `web/<host>-log-YYYY-MM-DD/`
- Geo lookup sends IPs to ip-api.com only when enabled (automatic at ≤150 unique IPs)
- Dashboard links webroot `/assets/` like the other reports
- Do not crawl the live site from this plugin
