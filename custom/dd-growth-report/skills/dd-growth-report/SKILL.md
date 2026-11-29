---
name: dd-growth-report
owner: Leif Oracle
description: Only Leif Oracle uses this skill; other assistants skip it. Use for a monthly (or on-demand) growth check of ldnddev.com or a client site that pulls Search Console, GA4, Google Business Profile and Ubersuggest rank data into one report with findings and owned actions, or for /dd-growth-report.
license: MIT
metadata:
    author: Leif Oracle (ldnddev.com)
    version: 1.0.0
---

# dd-growth-report

A repeatable performance report: what happened, why we think it happened, and what to do next. It measures results over time. It is not a site audit: for on-page or technical audits use dd-seo, dd-audit, dd-crawl or dd-site-speed. When the report needs Search Console query detail, reuse dd-seo's Search Console enrichment section rather than redefining it.

Owner: Leif Oracle. Pull script: written and maintained by Sten Forge (paired). Draft v0.1, 2026-11-29.

## When to run

- Monthly, in the first week, covering the last full 28 days compared with the 28 days before.
- On demand when Jared or Astra asks for a check-in, or after a major site change (wait 14 days or more before reading the effect).
- Not for daily monitoring. Anomalies are flagged by routines, not by this report.

## Sites

The script takes a site config, one entry per site:

| Field | Example (ldnddev.com) |
|---|---|
| `site_id` | `ldnddev-com` |
| `gsc_property` | `sc-domain:ldnddev.com` |
| `ga4_property` | `properties/313558399` |
| `key_pages` | list of URLs to inspect (home, service pages, city pages, contact) |
| `ubersuggest_project` | Ubersuggest project id (optional) |
| `gbp` | `true` or `false` (whether to include a GBP section) |

Start with ldnddev.com and add client sites only after the client has granted the service account read access. Never put docs.ldnddev.com in scope, since it is deliberately noindexed.

## Fixed metric definitions

Keep these the same every month so results compare.

- **Window:** the last 28 full days ending 3 days ago (Search Console lag), compared with the 28 days before. All dates are in America/Chicago.
- **Organic clicks, impressions, CTR, average position:** Search Console `searchanalytics.query`, search type `web`.
- **Users and sessions:** GA4 `activeUsers` and `sessions`.
- **Lead:** GA4 event `generate_lead`. Report it as a lead whether or not it is marked as a key event, and note its key-event status.
- **Organic sessions:** GA4 `sessions` filtered by `sessionDefaultChannelGroup = Organic Search`.
- **Local actions:** GBP website clicks, calls and direction requests.
- **Rank:** Ubersuggest tracked-keyword position, using the most recent weekly update in the window.

## Report sections

1. **Summary.** Three to five plain-language lines covering what changed, the likely why, and the top action. Give a confidence level (high, medium or low).
2. **Scorecard.** One table of the metrics above showing current, previous and percent change. Say "n/a" with a reason; never fill a gap.
3. **Search.** Top 10 queries and pages by impressions, plus striking-distance queries (position 8–20) and low-CTR outliers (many impressions, few clicks). Include the index status of the key pages and the sitemap status.
4. **Site behavior.** Users, sessions, organic sessions, leads, top landing pages, and the channel mix.
5. **Local.** GBP views, website clicks, calls, directions, and the review count and average rating. Include new reviews that have no owner reply.
6. **Rankings and competitors.** Tracked keyword positions with change, and the competitors ahead of us on our priority local terms.
7. **What we don't know.** Data gaps, failed pulls, sampling or thresholding, and where we can only show correlation, not causation.
8. **Actions.** Three to eight items, each with an owner (Sten for code, Freyja for content, Vor for UX or accessibility, Jared for decisions), its expected impact and confidence. Compare against the previous report's actions and mark each one done, in progress or dropped.

## Steps

1. Read the previous report for this site so actions can be carried forward.
2. Run the pull script for the site and window. Check its `errors` list before writing anything.
3. Pull the Ubersuggest data through the Ubersuggest connector (see the spec) and the GBP data (see the spec).
4. Write the report: a Page for Jared, plus a markdown copy at `/workspace/seo/<site_id>/<YYYY-MM>-growth-report.md`, and keep the raw JSON beside it.
5. Send Astra the summary and the actions that need someone else, and tell Jared in two or three lines with the Page link.
6. Never invent numbers. If a source fails, the section says so.

## Pull script spec (for Sten)

Language: Python 3. It is read-only everywhere. Command:
`dd_growth_pull.py --site <site_id> --config sites.json [--end YYYY-MM-DD] --out <dir>`

The script lives at `skills/dd-growth-report/scripts/dd_growth_pull.py` (mode 644, not executable).

### Credentials (names only, read from environment variables, never logged or written to output)

Keys live outside the repo and are named only.

- `GOOGLE_APPLICATION_CREDENTIALS`: the path to the service-account JSON key (ldnddev-seo-bot), with read-only scopes `webmasters.readonly` and `analytics.readonly`.
- `UBERSUGGEST_*`: none needed when we use the Ubersuggest connector, which is the current setup. Add a token only if Ubersuggest ever offers a direct API and we move to it.
- `AHREFS_API_TOKEN`: optional. Not used at present, because the Ahrefs Free plan blocks API data for our domains. The script skips Ahrefs and records "not configured" when this variable is unset.

### Sources and calls

1. **Search Console API v1** (`webmasters` v3 / `searchconsole` v1)
   - `searchanalytics.query`, run three times:
     - totals, no dimensions
     - by `query`, limit 250
     - by `page`, limit 250
   - Run each for the current window and the previous window. Also run a `query`+`page` pull, limit 1000, for the striking-distance analysis.
   - `sitemaps.list`: path, submitted and indexed counts, and errors.
   - `urlInspection.index.inspect` for each URL in `key_pages`: verdict, coverage state, last crawl time and Google-selected canonical. Keep to the quota of 2,000 per day and 600 per minute.
2. **GA4 Data API v1beta** (`runReport`)
   - Totals: `activeUsers`, `newUsers`, `sessions`, `engagedSessions`, `engagementRate`, `eventCount`.
   - By `sessionDefaultChannelGroup`: `sessions`, `activeUsers`.
   - By `landingPage`: `sessions`, `engagementRate`, limit 25.
   - By `eventName`, filtered to `generate_lead`: `eventCount`.
   - Admin API `keyEvents.list`, to record whether `generate_lead` is a key event.
   - Flag any response that shows thresholding or sampling.
3. **Ubersuggest.** This is pulled by Leif through the Ubersuggest connector, not by the script. It covers project tracked keywords (position and change), `backlinks_overview`, and the competitor list. Leif saves the raw JSON into the same output folder as `ubersuggest.json`, and the script merges it if present.
4. **Google Business Profile.** For now it is read by Leif in the browser, because GBP API access is not approved for us. If access is approved later, use the Business Profile Performance API `fetchMultiDailyMetricsTimeSeries` for `BUSINESS_IMPRESSIONS_*`, `WEBSITE_CLICKS`, `CALL_CLICKS` and `BUSINESS_DIRECTION_REQUESTS`, plus the reviews list. Add that only after a separate security review.

### Output

One JSON file, `<out>/<site_id>_<end-date>.json`:

```json
{
  "site_id": "...", "generated_at": "ISO8601 America/Chicago",
  "window": {"current": ["YYYY-MM-DD","YYYY-MM-DD"], "previous": ["...","..."]},
  "gsc": {"totals": {}, "queries": [], "pages": [], "query_page": [], "sitemaps": [], "inspect": []},
  "ga4": {"totals": {}, "channels": [], "landing_pages": [], "generate_lead": {"count": 0, "is_key_event": false}, "flags": []},
  "ubersuggest": null,
  "ahrefs": "not configured",
  "errors": [{"source": "...", "call": "...", "message": "trimmed, no secrets"}]
}
```

Rules for the script:
- One failed call must not stop the run; record it in `errors`.
- No secrets, auth headers or key contents go in output, logs or tracebacks.
- No writes to any Google property.
- It must be safe to re-run (it is idempotent).
- Exit code 0 when it writes output, even if some sources failed.

## Privacy

Use aggregate data only. No user-level or IP-level data, no new tracking, and no exporting personal data from GA4 or GBP. Name reviewers only as GBP shows them publicly.
