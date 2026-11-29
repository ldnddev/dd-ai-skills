#!/usr/bin/env python3
"""Read-only growth-data pull for the dd-growth-report skill.

Writes one JSON file of Search Console, GA4, and optional Ubersuggest
data for a single site and a 28-day window. It is safe to re-run: the
same arguments overwrite the same output file.

Credentials live outside this repo and are named only. This script
reads them from the environment:

- GOOGLE_APPLICATION_CREDENTIALS: path to a service-account JSON key
  used through google-auth with the webmasters.readonly and
  analytics.readonly scopes only. The file's contents are never read
  by this script directly, and are never printed or logged.
- AHREFS_API_TOKEN: optional. When unset, Ahrefs is skipped. When set,
  v0.1 still skips the call (the current plan does not use Ahrefs data)
  and never echoes the token.

The site config must not contain secrets, credential paths, tokens,
or custom API hosts. Allowed fields are listed in ALLOWED_CONFIG_KEYS.
key_pages must be https URLs with no userinfo.

One failed API call is recorded in the errors list and does not stop
the run. Exit code 0 means an output file was written, even if some
sources failed.

Do not install requirements from this tree. See REQUIREMENTS.md.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Callable, Mapping
from zoneinfo import ZoneInfo

TZ = ZoneInfo("America/Chicago")
WINDOW_DAYS = 28
LAG_DAYS = 3

WEBMASTERS_READONLY = "https://www.googleapis.com/auth/webmasters.readonly"
ANALYTICS_READONLY = "https://www.googleapis.com/auth/analytics.readonly"
ALLOWED_SCOPES = (WEBMASTERS_READONLY, ANALYTICS_READONLY)

ALLOWED_CONFIG_KEYS = frozenset(
    {
        "site_id",
        "gsc_property",
        "ga4_property",
        "key_pages",
        "ubersuggest_project",
        "gbp",
    }
)
FORBIDDEN_CONFIG_KEY_FRAGMENTS = (
    "secret",
    "token",
    "password",
    "passwd",
    "credential",
    "api_key",
    "apikey",
    "private_key",
    "auth",
    "header",
    "cookie",
    "endpoint",
    "base_url",
    "host",
    "proxy",
)

# Patterns used only to redact accidental secret material from error text.
_REDACT_RE = re.compile(
    r"(?is)("
    r"(authorization\s*[:=]\s*)\S+"
    r"|(bearer\s+)[A-Za-z0-9._\-+=/]+"
    r"|(GOOGLE_APPLICATION_CREDENTIALS\s*[:=]\s*)\S+"
    r"|(AHREFS_API_TOKEN\s*[:=]\s*)\S+"
    r"|(-----BEGIN[^-]*-----)(.*?)(-----END[^-]*-----)"
    r"|((?:ya29|AIza|sk-|ghp_|github_pat_|xox[baprs]-)[A-Za-z0-9._\-]+)"
    r")"
)


def redact(text: str) -> str:
    """Strip secret-like material from a message. Never used on full responses."""
    if not text:
        return ""
    def _sub(m: re.Match[str]) -> str:
        # Keep a short prefix label when we captured one; otherwise replace all.
        if m.group(2):
            return m.group(2) + "[redacted]"
        if m.group(3):
            return m.group(3) + "[redacted]"
        if m.group(4):
            return m.group(4) + "[redacted]"
        if m.group(5):
            return m.group(5) + "[redacted]"
        if m.group(6):
            return "[redacted-pem]"
        return "[redacted]"
    trimmed = " ".join(text.split())
    if len(trimmed) > 400:
        trimmed = trimmed[:400] + "…"
    return _REDACT_RE.sub(_sub, trimmed)


def chicago_now(now: datetime | None = None) -> datetime:
    if now is None:
        return datetime.now(TZ)
    if now.tzinfo is None:
        return now.replace(tzinfo=TZ)
    return now.astimezone(TZ)


def default_end_date(now: datetime | None = None) -> date:
    return chicago_now(now).date() - timedelta(days=LAG_DAYS)


def window_for(end: date) -> dict[str, list[str]]:
    current_end = end
    current_start = end - timedelta(days=WINDOW_DAYS - 1)
    previous_end = current_start - timedelta(days=1)
    previous_start = previous_end - timedelta(days=WINDOW_DAYS - 1)
    return {
        "current": [current_start.isoformat(), current_end.isoformat()],
        "previous": [previous_start.isoformat(), previous_end.isoformat()],
    }


def parse_end_date(value: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            f"--end must be YYYY-MM-DD, got {value!r}"
        ) from exc


def empty_payload(site_id: str, generated_at: str, window: dict[str, list[str]]) -> dict[str, Any]:
    return {
        "site_id": site_id,
        "generated_at": generated_at,
        "window": window,
        "gsc": {
            "totals": {"current": {}, "previous": {}},
            "queries": {"current": [], "previous": []},
            "pages": {"current": [], "previous": []},
            "query_page": [],
            "sitemaps": [],
            "inspect": [],
        },
        "ga4": {
            "totals": {},
            "channels": [],
            "landing_pages": [],
            "generate_lead": {"count": 0, "is_key_event": False},
            "flags": [],
        },
        "ubersuggest": None,
        "ahrefs": "not configured",
        "errors": [],
    }


def add_error(payload: dict[str, Any], source: str, call: str, message: str) -> None:
    payload["errors"].append(
        {
            "source": source,
            "call": call,
            "message": redact(message),
        }
    )


def safe_call(
    payload: dict[str, Any],
    source: str,
    call: str,
    fn: Callable[[], Any],
) -> Any:
    try:
        return fn()
    except Exception as exc:  # noqa: BLE001 — a failed source must not stop the run
        add_error(payload, source, call, f"{type(exc).__name__}: {exc}")
        return None


def credentials_env_is_set(env: Mapping[str, str]) -> bool:
    # Report only whether the name is set. Never log the path or file contents.
    value = env.get("GOOGLE_APPLICATION_CREDENTIALS")
    return bool(value and value.strip())


def load_google_credentials(env: Mapping[str, str]) -> Any:
    """Load ADC only when GOOGLE_APPLICATION_CREDENTIALS is set.

    Uses google.auth.default with the two read-only scopes. Does not open
    or parse the key file in this process.
    """
    if not credentials_env_is_set(env):
        raise RuntimeError(
            "GOOGLE_APPLICATION_CREDENTIALS is not set; skipping Google APIs"
        )
    from google.auth import default as google_auth_default

    creds, _project = google_auth_default(scopes=list(ALLOWED_SCOPES))
    return creds


class SearchConsoleClient:
    """Thin read-only wrapper around the Search Console API v1."""

    def __init__(self, creds: Any) -> None:
        from googleapiclient.discovery import build

        # Official discovery for searchconsole.googleapis.com only.
        self._svc = build(
            "searchconsole",
            "v1",
            credentials=creds,
            cache_discovery=False,
        )

    def searchanalytics_query(self, site_url: str, body: dict[str, Any]) -> Any:
        return self._svc.searchanalytics().query(siteUrl=site_url, body=body).execute()

    def sitemaps_list(self, site_url: str) -> Any:
        return self._svc.sitemaps().list(siteUrl=site_url).execute()

    def url_inspect(self, site_url: str, inspection_url: str) -> Any:
        return (
            self._svc.urlInspection()
            .index()
            .inspect(body={"inspectionUrl": inspection_url, "siteUrl": site_url})
            .execute()
        )


class GA4DataClient:
    def __init__(self, creds: Any) -> None:
        from google.analytics.data_v1beta import BetaAnalyticsDataClient

        self._client = BetaAnalyticsDataClient(credentials=creds)

    def run_report(self, property_id: str, request: dict[str, Any]) -> Any:
        from google.analytics.data_v1beta.types import RunReportRequest

        req = request.copy()
        req["property"] = property_id
        return self._client.run_report(request=RunReportRequest(**req))


class GA4AdminClient:
    def __init__(self, creds: Any) -> None:
        from google.analytics.admin_v1beta import AnalyticsAdminServiceClient

        self._client = AnalyticsAdminServiceClient(credentials=creds)

    def list_key_events(self, property_id: str) -> list[Any]:
        events = []
        for ev in self._client.list_key_events(parent=property_id):
            events.append(ev)
        return events


def build_clients(env: Mapping[str, str]) -> tuple[Any, Any, Any]:
    creds = load_google_credentials(env)
    return SearchConsoleClient(creds), GA4DataClient(creds), GA4AdminClient(creds)


def validate_https_url(url: str, field: str) -> str:
    if not isinstance(url, str) or not url.startswith("https://"):
        raise ValueError(f"{field} must be an https:// URL")
    # Reject userinfo (https://user:pass@host) and non-https schemes already covered.
    rest = url[len("https://") :]
    if "@" in rest.split("/", 1)[0]:
        raise ValueError(f"{field} must not contain userinfo")
    if any(ch.isspace() for ch in url):
        raise ValueError(f"{field} must not contain whitespace")
    return url


def validate_gsc_property(value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("gsc_property is required")
    value = value.strip()
    if value.startswith("sc-domain:"):
        domain = value[len("sc-domain:") :].strip()
        if not domain or "/" in domain or ":" in domain or "@" in domain:
            raise ValueError("gsc_property sc-domain value is not a bare domain")
        return value
    return validate_https_url(value, "gsc_property")


def validate_ga4_property(value: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"properties/\d+", value.strip()):
        raise ValueError("ga4_property must look like properties/<numbers>")
    return value.strip()


def load_site_config(config_path: Path, site_id: str) -> dict[str, Any]:
    raw = json.loads(config_path.read_text())
    if isinstance(raw, dict) and "sites" in raw:
        sites = raw["sites"]
    else:
        sites = raw
    if isinstance(sites, dict) and "site_id" in sites:
        entries = [sites]
    elif isinstance(sites, dict):
        entries = []
        for key, entry in sites.items():
            if not isinstance(entry, dict):
                raise ValueError("each site entry must be an object")
            item = dict(entry)
            item.setdefault("site_id", key)
            entries.append(item)
    elif isinstance(sites, list):
        entries = sites
    else:
        raise ValueError("config must be a list of sites, a map, or {\"sites\": ...}")

    match = None
    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError("each site entry must be an object")
        if entry.get("site_id") == site_id:
            match = entry
            break
    if match is None:
        raise ValueError(f"site_id {site_id!r} not found in config")

    unknown = set(match.keys()) - ALLOWED_CONFIG_KEYS
    if unknown:
        # Do not echo unknown values; they might have been used to pass secrets.
        raise ValueError(
            "config for this site has disallowed keys: "
            + ", ".join(sorted(unknown))
        )
    for key in match:
        lowered = key.lower()
        if any(frag in lowered for frag in FORBIDDEN_CONFIG_KEY_FRAGMENTS):
            raise ValueError(f"config key {key} is not allowed")

    site: dict[str, Any] = {"site_id": site_id}
    if "gsc_property" in match:
        site["gsc_property"] = validate_gsc_property(match["gsc_property"])
    if "ga4_property" in match:
        site["ga4_property"] = validate_ga4_property(match["ga4_property"])
    if "key_pages" in match:
        pages = match["key_pages"]
        if not isinstance(pages, list):
            raise ValueError("key_pages must be a list of https URLs")
        site["key_pages"] = [
            validate_https_url(p, f"key_pages[{i}]") for i, p in enumerate(pages)
        ]
    if "ubersuggest_project" in match:
        proj = match["ubersuggest_project"]
        if proj is not None and not isinstance(proj, (str, int)):
            raise ValueError("ubersuggest_project must be a name or id")
        site["ubersuggest_project"] = proj
    if "gbp" in match:
        if not isinstance(match["gbp"], bool):
            raise ValueError("gbp must be true or false")
        site["gbp"] = match["gbp"]
    return site


def gsc_query_body(start: str, end: str, dimensions: list[str] | None, row_limit: int | None) -> dict[str, Any]:
    body: dict[str, Any] = {
        "startDate": start,
        "endDate": end,
        "type": "web",
    }
    if dimensions:
        body["dimensions"] = dimensions
    if row_limit is not None:
        body["rowLimit"] = row_limit
    return body


def rows_from_gsc(resp: Any) -> list[dict[str, Any]]:
    if not resp:
        return []
    return list(resp.get("rows") or [])


def pull_gsc(
    payload: dict[str, Any],
    client: Any,
    site: dict[str, Any],
    window: dict[str, list[str]],
) -> None:
    site_url = site.get("gsc_property")
    if not site_url:
        add_error(payload, "gsc", "config", "gsc_property is missing; skipping Search Console")
        return
    if client is None:
        add_error(payload, "gsc", "client", "Search Console client is unavailable")
        return

    cur_start, cur_end = window["current"]
    prev_start, prev_end = window["previous"]

    def query(label: str, start: str, end: str, dims: list[str] | None, limit: int | None) -> Any:
        return safe_call(
            payload,
            "gsc",
            label,
            lambda: client.searchanalytics_query(
                site_url, gsc_query_body(start, end, dims, limit)
            ),
        )

    cur_totals = query("searchanalytics.query.totals.current", cur_start, cur_end, None, None)
    prev_totals = query("searchanalytics.query.totals.previous", prev_start, prev_end, None, None)
    payload["gsc"]["totals"] = {
        "current": (cur_totals or {}).get("rows", [None])[0] if cur_totals else {},
        "previous": (prev_totals or {}).get("rows", [None])[0] if prev_totals else {},
    }
    # When there are no rows, store an empty object rather than None.
    if payload["gsc"]["totals"]["current"] is None:
        payload["gsc"]["totals"]["current"] = {}
    if payload["gsc"]["totals"]["previous"] is None:
        payload["gsc"]["totals"]["previous"] = {}

    cur_q = query("searchanalytics.query.query.current", cur_start, cur_end, ["query"], 250)
    prev_q = query("searchanalytics.query.query.previous", prev_start, prev_end, ["query"], 250)
    payload["gsc"]["queries"] = {
        "current": rows_from_gsc(cur_q),
        "previous": rows_from_gsc(prev_q),
    }

    cur_p = query("searchanalytics.query.page.current", cur_start, cur_end, ["page"], 250)
    prev_p = query("searchanalytics.query.page.previous", prev_start, prev_end, ["page"], 250)
    payload["gsc"]["pages"] = {
        "current": rows_from_gsc(cur_p),
        "previous": rows_from_gsc(prev_p),
    }

    qp = query(
        "searchanalytics.query.query_page.current",
        cur_start,
        cur_end,
        ["query", "page"],
        1000,
    )
    payload["gsc"]["query_page"] = rows_from_gsc(qp)

    sm = safe_call(
        payload,
        "gsc",
        "sitemaps.list",
        lambda: client.sitemaps_list(site_url),
    )
    if sm is not None:
        payload["gsc"]["sitemaps"] = list(sm.get("sitemap") or sm.get("sitemaps") or [])

    inspect_results: list[dict[str, Any]] = []
    for url in site.get("key_pages") or []:
        result = safe_call(
            payload,
            "gsc",
            f"urlInspection.index.inspect:{url}",
            lambda u=url: client.url_inspect(site_url, u),
        )
        if result is not None:
            inspect_results.append({"url": url, "result": result})
    payload["gsc"]["inspect"] = inspect_results


def _dim_values(row: Any) -> list[str]:
    dims = getattr(row, "dimension_values", None)
    if dims is None and isinstance(row, dict):
        dims = row.get("dimensionValues") or row.get("dimension_values") or []
    out = []
    for d in dims or []:
        if isinstance(d, dict):
            out.append(d.get("value", ""))
        else:
            out.append(getattr(d, "value", "") or "")
    return out


def _metric_values(row: Any) -> list[str]:
    mets = getattr(row, "metric_values", None)
    if mets is None and isinstance(row, dict):
        mets = row.get("metricValues") or row.get("metric_values") or []
    out = []
    for m in mets or []:
        if isinstance(m, dict):
            out.append(m.get("value", ""))
        else:
            out.append(getattr(m, "value", "") or "")
    return out


def _ga4_rows(resp: Any) -> list[Any]:
    if resp is None:
        return []
    rows = getattr(resp, "rows", None)
    if rows is None and isinstance(resp, dict):
        rows = resp.get("rows")
    return list(rows or [])


def _ga4_flags(resp: Any) -> list[str]:
    flags: list[str] = []
    if resp is None:
        return flags
    meta = getattr(resp, "metadata", None)
    if meta is None and isinstance(resp, dict):
        meta = resp.get("metadata")
    if meta is None:
        return flags
    sampling = getattr(meta, "sampling_metadatas", None)
    if sampling is None and isinstance(meta, dict):
        sampling = meta.get("samplingMetadatas") or meta.get("sampling_metadatas")
    if sampling:
        flags.append("sampled")
    thresholding = getattr(meta, "data_loss_from_other_row", None)
    if thresholding is None and isinstance(meta, dict):
        thresholding = meta.get("dataLossFromOtherRow") or meta.get(
            "data_loss_from_other_row"
        )
    if thresholding:
        flags.append("thresholding")
    return flags


def _metric_map(names: list[str], values: list[str]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for name, raw in zip(names, values):
        try:
            if "." in raw:
                out[name] = float(raw)
            else:
                out[name] = int(raw)
        except (TypeError, ValueError):
            out[name] = raw
    return out


def _date_range(window_pair: list[str]) -> dict[str, str]:
    return {"start_date": window_pair[0], "end_date": window_pair[1]}


def pull_ga4(
    payload: dict[str, Any],
    data_client: Any,
    admin_client: Any,
    site: dict[str, Any],
    window: dict[str, list[str]],
) -> None:
    property_id = site.get("ga4_property")
    if not property_id:
        add_error(payload, "ga4", "config", "ga4_property is missing; skipping GA4")
        return
    if data_client is None:
        add_error(payload, "ga4", "client", "GA4 Data client is unavailable")
        return

    totals_metrics = [
        "activeUsers",
        "newUsers",
        "sessions",
        "engagedSessions",
        "engagementRate",
        "eventCount",
    ]

    def run(label: str, request: dict[str, Any]) -> Any:
        return safe_call(
            payload,
            "ga4",
            label,
            lambda: data_client.run_report(property_id, request),
        )

    # Totals for current and previous windows.
    totals: dict[str, Any] = {}
    for label, pair in (("current", window["current"]), ("previous", window["previous"])):
        resp = run(
            f"runReport.totals.{label}",
            {
                "date_ranges": [_date_range(pair)],
                "metrics": [{"name": m} for m in totals_metrics],
            },
        )
        rows = _ga4_rows(resp)
        totals[label] = _metric_map(totals_metrics, _metric_values(rows[0])) if rows else {}
        for flag in _ga4_flags(resp):
            if flag not in payload["ga4"]["flags"]:
                payload["ga4"]["flags"].append(flag)
    payload["ga4"]["totals"] = totals

    channels_resp = run(
        "runReport.channels.current",
        {
            "date_ranges": [_date_range(window["current"])],
            "dimensions": [{"name": "sessionDefaultChannelGroup"}],
            "metrics": [{"name": "sessions"}, {"name": "activeUsers"}],
        },
    )
    channels = []
    for row in _ga4_rows(channels_resp):
        dims = _dim_values(row)
        mets = _metric_map(["sessions", "activeUsers"], _metric_values(row))
        channels.append({"channel": dims[0] if dims else "", **mets})
    payload["ga4"]["channels"] = channels
    for flag in _ga4_flags(channels_resp):
        if flag not in payload["ga4"]["flags"]:
            payload["ga4"]["flags"].append(flag)

    landing_resp = run(
        "runReport.landing_pages.current",
        {
            "date_ranges": [_date_range(window["current"])],
            "dimensions": [{"name": "landingPage"}],
            "metrics": [{"name": "sessions"}, {"name": "engagementRate"}],
            "limit": 25,
        },
    )
    landing = []
    for row in _ga4_rows(landing_resp):
        dims = _dim_values(row)
        mets = _metric_map(["sessions", "engagementRate"], _metric_values(row))
        landing.append({"landing_page": dims[0] if dims else "", **mets})
    payload["ga4"]["landing_pages"] = landing
    for flag in _ga4_flags(landing_resp):
        if flag not in payload["ga4"]["flags"]:
            payload["ga4"]["flags"].append(flag)

    lead_resp = run(
        "runReport.generate_lead.current",
        {
            "date_ranges": [_date_range(window["current"])],
            "dimensions": [{"name": "eventName"}],
            "metrics": [{"name": "eventCount"}],
            "dimension_filter": {
                "filter": {
                    "field_name": "eventName",
                    "string_filter": {"value": "generate_lead", "match_type": "EXACT"},
                }
            },
        },
    )
    lead_count = 0
    rows = _ga4_rows(lead_resp)
    if rows:
        mets = _metric_values(rows[0])
        try:
            lead_count = int(mets[0]) if mets else 0
        except (TypeError, ValueError):
            lead_count = 0
    payload["ga4"]["generate_lead"]["count"] = lead_count
    for flag in _ga4_flags(lead_resp):
        if flag not in payload["ga4"]["flags"]:
            payload["ga4"]["flags"].append(flag)

    is_key = False
    if admin_client is None:
        add_error(payload, "ga4", "keyEvents.list", "GA4 Admin client is unavailable")
    else:
        events = safe_call(
            payload,
            "ga4",
            "keyEvents.list",
            lambda: admin_client.list_key_events(property_id),
        )
        if events is not None:
            names = []
            for ev in events:
                if isinstance(ev, dict):
                    names.append(ev.get("eventName") or ev.get("event_name") or ev.get("name") or "")
                else:
                    names.append(
                        getattr(ev, "event_name", None)
                        or getattr(ev, "eventName", None)
                        or getattr(ev, "name", "")
                        or ""
                    )
            is_key = any(
                n == "generate_lead" or n.endswith("/generate_lead") or n.endswith(":generate_lead")
                for n in names
            )
    payload["ga4"]["generate_lead"]["is_key_event"] = is_key


def merge_ubersuggest(payload: dict[str, Any], out_dir: Path) -> None:
    path = out_dir / "ubersuggest.json"
    if not path.is_file():
        payload["ubersuggest"] = None
        return
    try:
        data = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as exc:
        add_error(payload, "ubersuggest", "merge", f"could not read ubersuggest.json: {exc}")
        payload["ubersuggest"] = None
        return
    payload["ubersuggest"] = data


def ahrefs_status(env: Mapping[str, str]) -> str:
    # Never read or echo the token value beyond a set/unset check.
    token = env.get("AHREFS_API_TOKEN")
    if not token or not str(token).strip():
        return "not configured"
    # v0.1 does not call Ahrefs (Free plan has no API data for our domains).
    return "skipped (not used in v0.1)"


def output_path(out_dir: Path, site_id: str, end: date) -> Path:
    safe_id = re.sub(r"[^A-Za-z0-9._-]", "_", site_id)
    return out_dir / f"{safe_id}_{end.isoformat()}.json"


def run_pull(
    *,
    site_id: str,
    config_path: Path,
    end: date,
    out_dir: Path,
    env: Mapping[str, str] | None = None,
    gsc_client: Any = None,
    ga4_data_client: Any = None,
    ga4_admin_client: Any = None,
    now: datetime | None = None,
    build_clients_fn: Callable[[Mapping[str, str]], tuple[Any, Any, Any]] | None = None,
) -> Path:
    """Run the pull and write the JSON file. Clients may be injected for tests."""
    env = env if env is not None else os.environ
    generated_at = chicago_now(now).isoformat()
    window = window_for(end)
    payload = empty_payload(site_id, generated_at, window)
    payload["ahrefs"] = ahrefs_status(env)

    try:
        site = load_site_config(config_path, site_id)
    except Exception as exc:  # noqa: BLE001
        add_error(payload, "config", "load", f"{type(exc).__name__}: {exc}")
        site = {"site_id": site_id}

    need_google = ("gsc_property" in site) or ("ga4_property" in site)
    if need_google and gsc_client is None and ga4_data_client is None and ga4_admin_client is None:
        factory = build_clients_fn or build_clients
        clients = safe_call(payload, "google", "auth", lambda: factory(env))
        if clients is not None:
            gsc_client, ga4_data_client, ga4_admin_client = clients
        else:
            gsc_client = ga4_data_client = ga4_admin_client = None

    if "gsc_property" in site or "key_pages" in site:
        pull_gsc(payload, gsc_client, site, window)
    if "ga4_property" in site:
        pull_ga4(payload, ga4_data_client, ga4_admin_client, site, window)

    out_dir.mkdir(parents=True, exist_ok=True)
    merge_ubersuggest(payload, out_dir)

    dest = output_path(out_dir, site_id, end)
    # Final sweep: refuse to write if a secret-like env value leaked into JSON.
    rendered = json.dumps(payload, indent=2, default=str)
    token = env.get("AHREFS_API_TOKEN")
    if token and str(token).strip() and str(token) in rendered:
        raise RuntimeError("refusing to write output that contains AHREFS_API_TOKEN")
    cred_path = env.get("GOOGLE_APPLICATION_CREDENTIALS")
    # The path string itself should also stay out of the report.
    if cred_path and str(cred_path).strip() and str(cred_path) in rendered:
        raise RuntimeError(
            "refusing to write output that contains GOOGLE_APPLICATION_CREDENTIALS"
        )
    dest.write_text(rendered + "\n")
    return dest


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Read-only Search Console + GA4 pull for dd-growth-report."
    )
    p.add_argument("--site", required=True, help="site_id in the config")
    p.add_argument("--config", required=True, type=Path, help="path to sites.json")
    p.add_argument(
        "--end",
        type=parse_end_date,
        default=None,
        help="window end date YYYY-MM-DD (default: 3 days ago, America/Chicago)",
    )
    p.add_argument("--out", required=True, type=Path, help="output directory")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    end = args.end or default_end_date()
    dest = run_pull(
        site_id=args.site,
        config_path=args.config,
        end=end,
        out_dir=args.out,
    )
    # Print only the output path, never env or config secrets.
    print(str(dest))
    return 0


if __name__ == "__main__":
    sys.exit(main())
