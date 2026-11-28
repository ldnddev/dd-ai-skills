---
name: dd-log-analyzer
owner: Leif Oracle
description: >
  Analyze web server access logs into an ldnddev Framework dashboard of
  visitors, browsers versus crawlers, status codes, URLs, referrers, TLS,
  and optional country and network lookup. Use when the user shares an
  access log, asks who is hitting a site, wants top IPs, bot versus browser
  traffic, geo or ASN for blocking, or a GoAccess-style report. Triggers:
  access log, apache log, nginx log, siteground log, goaccess, top IPs,
  bot traffic, /dd-log-analyzer.
---

# dd-log-analyzer — Access log dashboard

Read combined or SiteGround access logs the user already has and write a
Framework dashboard under `web/<host>-log-YYYY-MM-DD/`.

This skill does not crawl or request the live site. That is **dd-crawl**.

## Workflow

1. Confirm the log path. Combined format and the SiteGround extended format
   (TLS and timing after the user agent) are both accepted. `.gz` is accepted.
   Blank lines are ignored.
2. Run the script. Geo lookup is **off by default**. Pass `--geo` only after
   telling the user that unique IP addresses will be sent to ip-api.com over
   unencrypted HTTP (the free tier has no HTTPS). `--no-geo` is accepted and
   does nothing, because lookup is already off.

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/scripts/run_log_analyzer.py /path/to/access.log

python3 ${CLAUDE_PLUGIN_ROOT}/scripts/run_log_analyzer.py /path/to/access.log --no-geo

python3 ${CLAUDE_PLUGIN_ROOT}/scripts/run_log_analyzer.py a.log b.log.gz \
  --output-dir ./out --top 20 --geo
```

3. Open `index.html` and report:
   - requests, unique visitors, bandwidth, time span, 404s
   - top IPs with client type and, when geo ran, place and network
   - browsers in the Browsers panel, named crawlers in Crawlers and automated clients
   - any cloud network that sent a normal browser user agent
4. Leave country blocks out of the recommendation. A home ISP in the site's
   own region is a visitor. Named crawlers (Googlebot, Bingbot, Applebot,
   Ahrefs, and the others the script recognizes) are crawlers. HTTP 418 on a
   SiteGround log is the host bot filter, often an uptime probe.

## Deliverables (`web/<host>-log-YYYY-MM-DD/`)

| File | Purpose |
|------|---------|
| `index.html` | Framework dashboard. Links webroot `/assets/` for the logo and theme. Inline CSS keeps the report readable when that sheet is absent. |
| `visitors.csv` | Every IP, with client, place, network, and hosting flag when geo ran |
| `requested-files.csv` | Non-static URLs |
| `not-found.csv` | HTTP 404 paths |
| `data.json` | Full panel rankings (capped at 500 rows each) |

Panels match a GoAccess report: overall totals, visitors per day, ASN, IPs,
geo, status, TLS, requested files, static files, operating systems, browsers,
crawlers, time of day, 404s, virtual hosts, referring sites, MIME types,
referrer URLs, and UTM campaigns.

## Options

| Flag | Default | Purpose |
|------|---------|---------|
| `--top` | 15 | Rows shown per panel. Charts show 8. |
| `--geo` | off | Opt in to the ip-api.com lookup (HTTP; free tier has no HTTPS) |
| `--no-geo` | no-op | Accepted for compatibility; lookup is already off |
| `--geo-auto-max` | ignored | Deprecated; automatic lookup was removed |
| `--output-dir` | `web/<host>-log-<date>/` | Output directory. Date is the log's end day. |

## Rules for agents

1. Run `run_log_analyzer.py`. Do not hand-count a large log.
2. Say when geo lookup ran, and that city is the network's registered location.
3. Do not invent ASNs or countries the JSON does not contain.
4. Only analyze logs the user is allowed to read.

## Notes

- Python 3 stdlib only.
- Percent is the share of all parsed requests. Max time and avg time are seconds, and stay blank when the log has no timing field.
- The hosting flag (`true` = cloud or datacenter) is the useful block signal. A single address from one hour is a thin sample.

## Related

- **dd-crawl** — live URL inventory, not a log parse
- **dd-site-speed** — PageSpeed, not access logs
- **dd-seo** — on-page SEO, not visitor logs
