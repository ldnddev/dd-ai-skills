#!/usr/bin/env python3
"""Parse combined and SiteGround access logs into dashboard aggregates.

Stdlib only. Geo lookup is optional and talks to ip-api.com.
"""

from __future__ import annotations

import json
import re
import urllib.request
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import parse_qs, urlparse

MONTHS = {
    "Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6,
    "Jul": 7, "Aug": 8, "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12,
}

LINE_RE = re.compile(
    r"^(?P<ip>\S+)\s+(?P<host>\S+)\s+\S+\s+\[(?P<ts>[^\]]+)\]\s+"
    r'"(?P<method>[A-Z]+)\s+(?P<target>\S+)\s+(?P<proto>HTTP/[^"]+)"\s+'
    r'(?P<status>\d{3})\s+(?P<bytes>\S+)\s+'
    r'"(?P<ref>[^"]*)"\s+"(?P<ua>[^"]*)"'
)
TAIL_RE = re.compile(
    r"\|\s*(?P<tls>TLS[\w.]+)\s*\|\s*(?P<a>\S+)\s+(?P<b>\S+)\s+(?P<c>\S+)"
)
TS_RE = re.compile(
    r"(\d{1,2})/([A-Za-z]{3})/(\d{4}):(\d{2}):(\d{2}):(\d{2})(?:\s+([+-]\d{4}))?"
)

STATIC_EXT = {
    "js", "css", "map", "png", "jpg", "jpeg", "gif", "svg", "ico", "webp",
    "avif", "woff", "woff2", "ttf", "eot", "otf", "mp4", "webm", "pdf",
}

EXT_MIME = {
    "html": "text/html", "htm": "text/html", "css": "text/css",
    "js": "application/javascript", "mjs": "application/javascript",
    "json": "application/json", "xml": "application/xml", "txt": "text/plain",
    "png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg",
    "gif": "image/gif", "svg": "image/svg+xml", "webp": "image/webp",
    "avif": "image/avif", "ico": "image/x-icon",
    "woff": "font/woff", "woff2": "font/woff2", "ttf": "font/ttf",
    "eot": "application/vnd.ms-fontobject", "otf": "font/otf",
    "pdf": "application/pdf", "mp4": "video/mp4", "webm": "video/webm",
    "php": "application/x-httpd-php", "map": "application/json",
}

# Specific product names before the generic "bot" catch-all.
BOT_RULES: tuple[tuple[str, str], ...] = (
    ("ahrefsbot", "AhrefsBot"),
    ("applebot", "Applebot"),
    ("googleother", "GoogleOther"),
    ("googlebot", "Googlebot"),
    ("adsbot-google", "AdsBot-Google"),
    ("bingbot", "Bingbot"),
    ("oai-searchbot", "OAI-SearchBot"),
    ("chatgpt-user", "ChatGPT-User"),
    ("gptbot", "GPTBot"),
    ("claudebot", "ClaudeBot"),
    ("anthropic-ai", "Anthropic"),
    ("ccbot", "CCBot"),
    ("youbot", "YouBot"),
    ("petalbot", "PetalBot"),
    ("bytespider", "Bytespider"),
    ("seznambot", "SeznamBot"),
    ("uptimerobot", "UptimeRobot"),
    ("wpumbrella", "WP Umbrella"),
    ("wordpress/", "WordPress"),
    ("semrush", "Semrush"),
    ("mj12bot", "MJ12bot"),
    ("dotbot", "DotBot"),
    ("baiduspider", "Baiduspider"),
    ("yandexbot", "YandexBot"),
    ("duckduckbot", "DuckDuckBot"),
    ("facebookexternalhit", "Facebook"),
    ("twitterbot", "Twitterbot"),
    ("amazonbot", "Amazonbot"),
    ("slurp", "Yahoo Slurp"),
)

STORE_CAP = 500


@dataclass
class Bucket:
    hits: int = 0
    ips: set[str] = field(default_factory=set)
    nbytes: int = 0
    time_sum: float = 0.0
    time_max: float = 0.0
    time_n: int = 0

    def add(self, ip: str, nbytes: int, secs: float | None) -> None:
        self.hits += 1
        self.ips.add(ip)
        self.nbytes += nbytes
        if secs is None:
            return
        self.time_sum += secs
        self.time_n += 1
        if secs > self.time_max:
            self.time_max = secs


@dataclass
class IpStat:
    bucket: Bucket = field(default_factory=Bucket)
    uas: Counter = field(default_factory=Counter)


def parse_ts(raw: str) -> datetime | None:
    match = TS_RE.search(raw.strip())
    if not match:
        return None
    day, mon, year, hh, mm, ss, tz = match.groups()
    month = MONTHS.get(mon.title() if mon[:1].isupper() else mon.capitalize())
    if month is None:
        month = MONTHS.get(mon[:1].upper() + mon[1:].lower())
    if month is None:
        return None
    base = datetime(int(year), month, int(day), int(hh), int(mm), int(ss))
    if not tz:
        return base.replace(tzinfo=timezone.utc)
    sign = 1 if tz[0] == "+" else -1
    offset = timedelta(hours=int(tz[1:3]), minutes=int(tz[3:5])) * sign
    return base.replace(tzinfo=timezone(offset))


def parse_secs(token: str) -> float | None:
    try:
        return float(token)
    except ValueError:
        return None


def tail_meta(rest: str) -> tuple[str | None, float | None]:
    match = TAIL_RE.search(rest)
    if not match:
        return None, None
    secs = None
    for token in (match.group("c"), match.group("b"), match.group("a")):
        secs = parse_secs(token)
        if secs is not None:
            break
    return match.group("tls"), secs


def path_only(target: str) -> str:
    path = target.split("?", 1)[0]
    return path or "/"


def extension_of(path: str) -> str:
    name = path.rsplit("/", 1)[-1]
    if "." not in name:
        return ""
    return name.rsplit(".", 1)[-1].lower()[:16]


def mime_of(path: str) -> str:
    ext = extension_of(path)
    if ext in EXT_MIME:
        return EXT_MIME[ext]
    if path.endswith("/") or ext == "":
        return "text/html"
    return "application/octet-stream"


def is_static(path: str) -> bool:
    return extension_of(path) in STATIC_EXT


def utm_label(target: str) -> str | None:
    query = parse_qs(urlparse(target).query)
    parts: list[str] = []
    for key in ("utm_source", "utm_medium", "utm_campaign"):
        values = query.get(key) or []
        value = values[0].strip() if values else ""
        if value:
            parts.append(f"{key[4:]}={value}")
    return " ".join(parts) if parts else None


def referrer_host(ref: str) -> str | None:
    if not ref or ref == "-":
        return None
    if "://" not in ref:
        return None
    host = urlparse(ref).hostname
    return host.lower() if host else None


def detect_os(ua: str) -> str:
    low = ua.lower()
    if "android" in low:
        return "Android"
    if "iphone" in low or "ipad" in low:
        return "iOS"
    if "windows" in low:
        return "Windows"
    if "mac os" in low or "macintosh" in low:
        return "macOS"
    if "cros" in low:
        return "ChromeOS"
    if "linux" in low:
        return "Linux"
    return "Other"


def classify_ua(ua: str) -> tuple[str, str]:
    """Return (group, label). group is 'browser' or 'client'."""
    if not ua or ua == "-":
        return "client", "No user agent"
    low = ua.lower()
    for needle, label in BOT_RULES:
        if needle in low:
            return "client", label
    if any(token in low for token in ("bot", "spider", "crawler", "slurp")):
        return "client", "Other bot"
    if "edg/" in low:
        family = "Edge"
    elif "opr/" in low or "opera" in low:
        family = "Opera"
    elif "chrome/" in low or "crios/" in low:
        family = "Chrome"
    elif "firefox/" in low or "fxios/" in low:
        family = "Firefox"
    elif "safari/" in low:
        return "browser", "Safari"
    elif "mozilla/" in low:
        family = "Other"
    else:
        return "client", "Other app"
    return "browser", family


def bump(store: dict[str, Bucket], key: str, ip: str, nbytes: int, secs: float | None) -> None:
    bucket = store.get(key)
    if bucket is None:
        bucket = Bucket()
        store[key] = bucket
    bucket.add(ip, nbytes, secs)


def rows_from_buckets(buckets: dict[str, Bucket], total_hits: int) -> list[dict]:
    ordered = sorted(buckets.items(), key=lambda item: (-item[1].hits, item[0].lower()))
    return _rows(ordered, total_hits)


def rows_in_order(labels: list[str], buckets: dict[str, Bucket], total_hits: int) -> list[dict]:
    ordered = [(label, buckets.get(label) or Bucket()) for label in labels]
    return _rows(ordered, total_hits)


def _rows(ordered: list[tuple[str, Bucket]], total_hits: int) -> list[dict]:
    rows: list[dict] = []
    cumul = 0
    for label, bucket in ordered:
        cumul += bucket.hits
        avg = (bucket.time_sum / bucket.time_n) if bucket.time_n else None
        rows.append({
            "label": label,
            "hits": bucket.hits,
            "visitors": len(bucket.ips),
            "pct": (bucket.hits / total_hits * 100) if total_hits else 0.0,
            "bandwidth": bucket.nbytes,
            "cumul_pct": (cumul / total_hits * 100) if total_hits else 0.0,
            "max_ts": bucket.time_max if bucket.time_n else None,
            "avg_ts": avg,
            "detail": "",
        })
    return rows


def lookup_ips(ips: list[str], timeout: float = 30) -> dict[str, dict]:
    """Country, region, city, ISP, ASN, and hosting flag from ip-api.com.

    The free batch endpoint is unencrypted HTTP only (https is a paid feature).
    Callers must opt in (the CLI default is off). Returns {} when the lookup fails.
    """
    found: dict[str, dict] = {}
    fields = "status,message,country,regionName,city,isp,as,hosting,query"
    for start in range(0, len(ips), 100):
        chunk = ips[start:start + 100]
        body = json.dumps([{"query": ip, "fields": fields} for ip in chunk]).encode()
        request = urllib.request.Request(
            "http://ip-api.com/batch",
            data=body,
            headers={"Content-Type": "application/json", "User-Agent": "dd-log-analyzer"},
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                payload = json.loads(response.read().decode())
        except Exception:
            return found
        if not isinstance(payload, list):
            return found
        for item in payload:
            if isinstance(item, dict) and item.get("status") == "success" and item.get("query"):
                found[item["query"]] = item
    return found


def _place(city: str, region: str, country: str) -> str:
    parts: list[str] = []
    for part in (city, region, country):
        if not part:
            continue
        low = part.lower()
        if any(low == have.lower() or low in have.lower() or have.lower() in low for have in parts):
            continue
        parts.append(part)
    return ", ".join(parts)


def _ip_detail(ip_row: dict) -> str:
    place = _place(ip_row.get("city") or "", ip_row.get("region") or "", ip_row.get("country") or "")
    network = ip_row.get("isp") or ip_row.get("asn") or ""
    kind = "Cloud / datacenter" if ip_row.get("hosting") is True else ""
    client = ip_row.get("client") or ""
    return " · ".join(part for part in (place, network, kind, client) if part)


def build_report(
    paths: list[Path],
    *,
    geo: dict[str, dict] | None = None,
    geo_status: str = "skipped",
) -> dict:
    ips: dict[str, IpStat] = {}
    panels: dict[str, dict[str, Bucket]] = {
        name: {}
        for name in (
            "days", "status", "tls", "files", "static", "os", "browsers",
            "hours", "not_found", "vhosts", "ref_sites", "mime", "ref_urls",
            "utm", "clients",
        )
    }
    files: set[str] = set()
    parsed = 0
    excluded = 0
    valid = 0
    failed = 0
    not_found = 0
    static_hits = 0
    referrer_hits = 0
    bandwidth = 0
    first_ts: datetime | None = None
    last_ts: datetime | None = None
    vhost_counts: Counter[str] = Counter()

    for path in paths:
        opener = path.open
        if path.suffix == ".gz":
            import gzip
            handle = gzip.open(path, "rt", encoding="utf-8", errors="replace")
        else:
            handle = opener("r", encoding="utf-8", errors="replace")
        with handle:
            for raw in handle:
                line = raw.strip()
                if not line:
                    continue
                match = LINE_RE.match(line)
                if not match:
                    excluded += 1
                    continue
                item = match.groupdict()
                ip = item["ip"]
                host = item["host"]
                target = item["target"]
                status = item["status"]
                nbytes = int(item["bytes"]) if item["bytes"].isdigit() else 0
                ref = item["ref"]
                ua = item["ua"]
                when = parse_ts(item["ts"])
                tls, secs = tail_meta(line[match.end():])
                path_value = path_only(target)
                files.add(path_value)
                parsed += 1
                bandwidth += nbytes
                vhost_counts[host] += 1
                if status.startswith(("4", "5")):
                    failed += 1
                else:
                    valid += 1
                if status == "404":
                    not_found += 1
                if when is not None:
                    if first_ts is None or when < first_ts:
                        first_ts = when
                    if last_ts is None or when > last_ts:
                        last_ts = when

                stat = ips.get(ip)
                if stat is None:
                    stat = IpStat()
                    ips[ip] = stat
                stat.bucket.add(ip, nbytes, secs)
                if ua:
                    stat.uas[ua] += 1

                day = when.strftime("%Y-%m-%d") if when else "Unknown time"
                hour = when.strftime("%H:00") if when else None
                bump(panels["days"], day, ip, nbytes, secs)
                bump(panels["status"], status, ip, nbytes, secs)
                bump(panels["tls"], tls or "Not recorded", ip, nbytes, secs)
                bump(panels["vhosts"], host, ip, nbytes, secs)
                bump(panels["os"], detect_os(ua), ip, nbytes, secs)
                group, label = classify_ua(ua)
                if group == "browser":
                    bump(panels["browsers"], label, ip, nbytes, secs)
                else:
                    bump(panels["clients"], label, ip, nbytes, secs)
                if is_static(path_value):
                    static_hits += 1
                    bump(panels["static"], path_value, ip, nbytes, secs)
                else:
                    bump(panels["files"], path_value, ip, nbytes, secs)
                bump(panels["mime"], mime_of(path_value), ip, nbytes, secs)
                if status == "404":
                    bump(panels["not_found"], path_value, ip, nbytes, secs)
                if hour is not None:
                    bump(panels["hours"], hour, ip, nbytes, secs)
                site = referrer_host(ref)
                if site:
                    referrer_hits += 1
                    bump(panels["ref_sites"], site, ip, nbytes, secs)
                    bump(panels["ref_urls"], path_only(ref), ip, nbytes, secs)
                else:
                    bump(panels["ref_sites"], "No referrer", ip, nbytes, secs)
                campaign = utm_label(target)
                if campaign:
                    bump(panels["utm"], campaign, ip, nbytes, secs)

    total = parsed
    hour_labels = [f"{hour:02d}:00" for hour in range(24)]
    day_labels = sorted(label for label in panels["days"] if label != "Unknown time")
    if "Unknown time" in panels["days"]:
        day_labels.append("Unknown time")

    def stored(name: str, rows: list[dict]) -> list[dict]:
        return rows[:STORE_CAP]

    panel_counts = {
        "days": len(panels["days"]),
        "status": len(panels["status"]),
        "tls": len(panels["tls"]),
        "files": len(panels["files"]),
        "static": len(panels["static"]),
        "os": len(panels["os"]),
        "browsers": len(panels["browsers"]),
        "hours": 24,
        "not_found": len(panels["not_found"]),
        "vhosts": len(panels["vhosts"]),
        "ref_sites": len(panels["ref_sites"]),
        "mime": len(panels["mime"]),
        "ref_urls": len(panels["ref_urls"]),
        "utm": len(panels["utm"]),
        "clients": len(panels["clients"]),
        "ips": len(ips),
    }

    ip_rows = []
    for ip, stat in sorted(ips.items(), key=lambda item: (-item[1].bucket.hits, item[0])):
        ua = stat.uas.most_common(1)[0][0] if stat.uas else ""
        group, label = classify_ua(ua)
        info = geo.get(ip, {}) if geo else {}
        hosting = info.get("hosting") if info else None
        row = {
            "label": ip,
            "hits": stat.bucket.hits,
            "visitors": 1,
            "pct": (stat.bucket.hits / total * 100) if total else 0.0,
            "bandwidth": stat.bucket.nbytes,
            "cumul_pct": 0.0,
            "max_ts": stat.bucket.time_max if stat.bucket.time_n else None,
            "avg_ts": (stat.bucket.time_sum / stat.bucket.time_n) if stat.bucket.time_n else None,
            "detail": "",
            "country": info.get("country") or "",
            "region": info.get("regionName") or "",
            "city": info.get("city") or "",
            "isp": info.get("isp") or "",
            "asn": info.get("as") or "",
            "hosting": hosting if isinstance(hosting, bool) else None,
            "client": label,
            "client_group": group,
            "ua": ua,
        }
        row["detail"] = _ip_detail(row)
        ip_rows.append(row)
    cumul_hits = 0
    for row in ip_rows:
        cumul_hits += row["hits"]
        row["cumul_pct"] = (cumul_hits / total * 100) if total else 0.0

    asn_buckets: dict[str, Bucket] = {}
    geo_buckets: dict[str, Bucket] = {}
    if geo:
        for row in ip_rows:
            asn_key = row["asn"] or "Unknown"
            country_key = row["country"] or "Unknown"
            asn_bucket = asn_buckets.setdefault(asn_key, Bucket())
            geo_bucket = geo_buckets.setdefault(country_key, Bucket())
            for bucket in (asn_bucket, geo_bucket):
                bucket.hits += row["hits"]
                bucket.ips.add(row["label"])
                bucket.nbytes += row["bandwidth"]
                if row["max_ts"] is not None and row["avg_ts"] is not None:
                    bucket.time_n += row["hits"]
                    bucket.time_sum += row["avg_ts"] * row["hits"]
                    if row["max_ts"] > bucket.time_max:
                        bucket.time_max = row["max_ts"]

    notes: dict[str, str] = {}
    if geo_status == "skipped":
        notes["asn"] = "Country and network were not looked up. Re-run with geo lookup enabled to fill ASN and geo."
        notes["geo"] = notes["asn"]
    elif geo_status == "failed" or not geo:
        notes["asn"] = "The geo lookup returned nothing, so ASN and country are empty."
        notes["geo"] = notes["asn"]
    if not panels["utm"]:
        notes["utm"] = "No utm_source, utm_medium, or utm_campaign values in this log."
    if not panels["not_found"]:
        notes["not_found"] = "No HTTP 404 responses."

    def finish(name: str, rows: list[dict]) -> list[dict]:
        panel_counts[name] = len(rows)
        return stored(name, rows)

    report_panels = {
        "days": finish("days", rows_in_order(day_labels, panels["days"], total)),
        "status": finish("status", rows_from_buckets(panels["status"], total)),
        "tls": finish("tls", rows_from_buckets(panels["tls"], total)),
        "files": finish("files", rows_from_buckets(panels["files"], total)),
        "static": finish("static", rows_from_buckets(panels["static"], total)),
        "os": finish("os", rows_from_buckets(panels["os"], total)),
        "browsers": finish("browsers", rows_from_buckets(panels["browsers"], total)),
        "hours": rows_in_order(hour_labels, panels["hours"], total),
        "not_found": finish("not_found", rows_from_buckets(panels["not_found"], total)),
        "vhosts": finish("vhosts", rows_from_buckets(panels["vhosts"], total)),
        "ref_sites": finish("ref_sites", rows_from_buckets(panels["ref_sites"], total)),
        "mime": finish("mime", rows_from_buckets(panels["mime"], total)),
        "ref_urls": finish("ref_urls", rows_from_buckets(panels["ref_urls"], total)),
        "utm": finish("utm", rows_from_buckets(panels["utm"], total)),
        "clients": finish("clients", rows_from_buckets(panels["clients"], total)),
        "ips": ip_rows[:STORE_CAP],
        "asn": finish("asn", rows_from_buckets(asn_buckets, total) if asn_buckets else []),
        "geo": finish("geo", rows_from_buckets(geo_buckets, total) if geo_buckets else []),
    }
    panel_counts["ips"] = len(ips)
    panel_counts["hours"] = 24

    host = vhost_counts.most_common(1)[0][0] if vhost_counts else "access-log"
    return {
        "summary": {
            "requests": parsed,
            "valid": valid,
            "failed": failed,
            "visitors": len(ips),
            "unique_files": len(files),
            "referrers": referrer_hits,
            "not_found": not_found,
            "static": static_hits,
            "bandwidth": bandwidth,
            "excluded": excluded,
        },
        "panels": report_panels,
        "panel_counts": panel_counts,
        "notes": notes,
        "meta": {
            "files": [str(path) for path in paths],
            "log_bytes": sum(path.stat().st_size for path in paths if path.is_file()),
            "time_start": first_ts.isoformat() if first_ts else "",
            "time_end": last_ts.isoformat() if last_ts else "",
            "host": host,
            "geo_status": geo_status if geo or geo_status != "ok" else "failed",
        },
    }
