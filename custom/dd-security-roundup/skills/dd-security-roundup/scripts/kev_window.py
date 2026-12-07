#!/usr/bin/env python3
"""Filter the CISA Known Exploited Vulnerabilities catalog. Read-only, no key.

Examples:
  kev_window.py --start 2026-11-30 --end 2026-12-07 --keyword drupal --keyword wordpress --out kev_hits.json
  kev_window.py --cve CVE-2026-0001 --cve CVE-2026-0002 --out kev_check.json

A record is kept when its dateAdded is inside the window (inclusive) AND it
matches any keyword, or when its cveID is in --cve (any date). With no window
and no keyword, only the --cve matches are kept.

The catalog is about 2 MB. This script allows up to 10 MB. Some web-fetch tools
truncate near 512 KB, so use this script for the full file.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

import roundup_common as rc

KEV_HOST = "www.cisa.gov"
KEV_URL = f"https://{KEV_HOST}/sites/default/files/feeds/known_exploited_vulnerabilities.json"


def filter_kev(catalog: dict, start: date | None, end: date | None, keywords: list[str], cves: list[str]) -> list:
    wanted = {c.upper() for c in cves}
    kws = [k.lower() for k in keywords]
    out = []
    for item in catalog.get("vulnerabilities", []):
        if item.get("cveID", "").upper() in wanted:
            out.append(item)
            continue
        if start is None or end is None:
            continue
        added = date.fromisoformat(item["dateAdded"])
        if not (start <= added <= end):
            continue
        hay = " ".join(str(item.get(k, "")) for k in ("cveID", "vendorProject", "product", "shortDescription")).lower()
        if not kws or any(k in hay for k in kws):
            out.append(item)
    return out


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--start", help="dateAdded window start, YYYY-MM-DD")
    p.add_argument("--end", help="dateAdded window end, YYYY-MM-DD (inclusive)")
    p.add_argument("--keyword", action="append", default=[], help="repeatable, case-insensitive")
    p.add_argument("--cve", action="append", default=[], help="repeatable CVE id to look up")
    p.add_argument("--out", required=True)
    args = p.parse_args(argv)
    if bool(args.start) != bool(args.end):
        print("error: give both --start and --end, or neither", file=sys.stderr)
        return 1
    try:
        start = date.fromisoformat(args.start) if args.start else None
        end = date.fromisoformat(args.end) if args.end else None
        status, body, _headers = rc.fetch(KEV_URL, [KEV_HOST], timeout=120)
        if status != 200:
            raise rc.FetchError(f"HTTP {status}")
        hits = filter_kev(json.loads(body), start, end, args.keyword, args.cve)
    except (ValueError, rc.FetchError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    Path(args.out).write_text(json.dumps(hits, indent=1))
    print(f"{len(hits)} KEV records written to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
