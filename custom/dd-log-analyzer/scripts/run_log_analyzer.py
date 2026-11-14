#!/usr/bin/env python3
"""Analyze access logs and write an ldnddev Framework dashboard."""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from generate_dashboard import default_web_dir, log_date, write_bundle
from parse_log import build_report, lookup_ips

GEO_AUTO_MAX = 150


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Turn web access logs into a visitor, bot, and bandwidth dashboard.",
    )
    parser.add_argument("logs", nargs="+", type=Path, help="Access log files (.gz accepted)")
    parser.add_argument("--output-dir", type=Path, help="Dashboard directory. Default: web/<host>-log-<date>/")
    parser.add_argument("--top", type=int, default=15, help="Rows to show per panel (default 15)")
    parser.add_argument("--geo", action="store_true", help="Look up country and network even for large logs")
    parser.add_argument("--no-geo", action="store_true", help="Do not send IP addresses to a geo service")
    parser.add_argument(
        "--geo-auto-max",
        type=int,
        default=GEO_AUTO_MAX,
        help=f"Auto geo lookup only when unique IPs are at or below this count (default {GEO_AUTO_MAX})",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.geo and args.no_geo:
        print("Use either --geo or --no-geo.", file=sys.stderr)
        return 2
    if args.top < 1:
        print("--top must be at least 1.", file=sys.stderr)
        return 2
    missing = [path for path in args.logs if not path.is_file()]
    if missing:
        for path in missing:
            print(f"Log not found: {path}", file=sys.stderr)
        return 2

    started = time.perf_counter()
    report = build_report(args.logs, geo=None, geo_status="skipped")
    visitors = report["summary"]["visitors"]
    if report["summary"]["requests"] == 0:
        print(
            f"No combined-log lines parsed ({report['summary']['excluded']} unparsed). "
            "Expected IP, timestamp, quoted request, status, bytes, referrer, and user agent.",
            file=sys.stderr,
        )
        return 1

    do_geo = False
    if args.no_geo:
        do_geo = False
    elif args.geo:
        do_geo = True
    elif visitors <= args.geo_auto_max:
        do_geo = True

    geo_status = "skipped"
    geo: dict = {}
    if do_geo and visitors:
        ips = [row["label"] for row in report["panels"]["ips"]]
        print(f"Looking up {len(ips)} addresses via ip-api.com …", file=sys.stderr)
        geo = lookup_ips(ips)
        geo_status = "ok" if geo else "failed"
        if geo_status == "failed":
            print("Geo lookup failed. Dashboard will omit country and ASN.", file=sys.stderr)
        report = build_report(args.logs, geo=geo, geo_status=geo_status)
    else:
        if not args.no_geo and visitors > args.geo_auto_max:
            print(
                f"{visitors} unique IPs is above {args.geo_auto_max}. "
                "Skipping geo lookup. Pass --geo to send them anyway.",
                file=sys.stderr,
            )

    report["meta"]["elapsed_s"] = round(time.perf_counter() - started, 3)
    report["meta"]["generated"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    output = args.output_dir or default_web_dir(report["meta"]["host"], log_date(report))
    index = write_bundle(output, report, top=args.top)
    summary = report["summary"]
    print(f"Parsed {summary['requests']} requests ({summary['excluded']} unparsed) from {len(args.logs)} file(s).")
    print(f"Visitors {summary['visitors']} · bandwidth {summary['bandwidth']} bytes · 404s {summary['not_found']}.")
    print(f"Geo: {report['meta']['geo_status']}.")
    print(f"Dashboard: {index}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
