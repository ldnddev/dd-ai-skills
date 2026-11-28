#!/usr/bin/env python3
"""Unit tests for dd-log-analyzer (stdlib, no network)."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from unittest import mock

from generate_dashboard import write_bundle
from parse_log import build_report, classify_ua, parse_ts
from run_log_analyzer import main, parse_args

SITEGROUND = (
    '203.0.113.10 example.com - [14/Nov/2026:02:58:34 +0000] '
    '"GET /wp-content/app.js?ver=1 HTTP/2.0" 200 100 '
    '"https://example.com/page/" '
    '"Mozilla/5.0 (compatible; AhrefsBot/7.0; +http://ahrefs.com/robot/)" '
    "| TLSv1.3 | - - 1.250 - 0 NC:000000\n"
)
BROWSER = (
    '198.51.100.4 example.com - [14/Nov/2026:03:01:00 +0000] '
    '"GET /hello?utm_source=newsletter&utm_medium=email&utm_campaign=spring HTTP/1.1" 404 50 '
    '"-" '
    '"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
    '(KHTML, like Gecko) Chrome/150.0.0.0 Safari/537.36"\n'
)
EVIL = (
    '198.51.100.8 example.com - [14/Nov/2026:03:02:00 +0000] '
    '"GET /<script>alert(1)</script> HTTP/1.1" 200 10 "-" '
    '"Mozilla/5.0 (X11; Linux x86_64; rv:142.0) Gecko/20100101 Firefox/142.0"\n'
)
CLASSIC = (
    '192.0.2.20 - - [14/Nov/2026:04:00:00 +0000] '
    '"HEAD / HTTP/1.1" 200 0 "-" "WordPress/7.1.4; https://example.com"\n'
)


class TestParse(unittest.TestCase):
    def test_timestamp_ignores_locale(self):
        when = parse_ts("14/Nov/2026:02:58:34 +0000")
        self.assertIsNotNone(when)
        assert when is not None
        self.assertEqual(when.year, 2026)
        self.assertEqual(when.month, 11)
        self.assertEqual(when.hour, 2)

    def test_classify_bots_and_browsers(self):
        self.assertEqual(classify_ua("Mozilla/5.0 (compatible; AhrefsBot/7.0)")[1], "AhrefsBot")
        self.assertEqual(
            classify_ua("Mozilla/5.0 (Windows NT 10.0) Chrome/150.0.0.0 Safari/537.36")[0],
            "browser",
        )
        self.assertEqual(classify_ua("WordPress/7.1.4; https://example.com")[1], "WordPress")

    def test_aggregate_siteground_and_combined(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "access.log"
            path.write_text(SITEGROUND + BROWSER + EVIL + CLASSIC + "\nnot a log line\n", encoding="utf-8")
            report = build_report([path], geo_status="skipped")
            summary = report["summary"]
            self.assertEqual(summary["requests"], 4)
            self.assertEqual(summary["excluded"], 1)
            self.assertEqual(summary["visitors"], 4)
            self.assertEqual(summary["not_found"], 1)
            self.assertEqual(summary["static"], 1)
            self.assertEqual(summary["failed"], 1)
            labels = {row["label"] for row in report["panels"]["clients"]}
            self.assertIn("AhrefsBot", labels)
            self.assertIn("WordPress", labels)
            browsers = {row["label"] for row in report["panels"]["browsers"]}
            self.assertIn("Chrome", browsers)
            self.assertIn("Firefox", browsers)
            self.assertEqual(report["panels"]["utm"][0]["label"], "source=newsletter medium=email campaign=spring")
            self.assertEqual(report["panels"]["tls"][0]["label"] in {"TLSv1.3", "Not recorded"}, True)
            tls = {row["label"]: row["hits"] for row in report["panels"]["tls"]}
            self.assertEqual(tls["TLSv1.3"], 1)
            self.assertEqual(tls["Not recorded"], 3)
            ahrefs = next(row for row in report["panels"]["clients"] if row["label"] == "AhrefsBot")
            self.assertAlmostEqual(ahrefs["max_ts"], 1.25)
            self.assertEqual(report["meta"]["host"], "example.com")


class TestDashboard(unittest.TestCase):
    def test_html_escapes_and_uses_brand_shell(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "access.log"
            path.write_text(SITEGROUND + BROWSER + EVIL, encoding="utf-8")
            report = build_report([path], geo={
                "203.0.113.10": {
                    "country": "United States",
                    "regionName": "Virginia",
                    "city": "Ashburn",
                    "isp": "Ahrefs",
                    "as": "AS140577 Ahrefs",
                    "hosting": False,
                },
            }, geo_status="ok")
            index = write_bundle(Path(tmp) / "out", report, top=10)
            text = index.read_text(encoding="utf-8")
            self.assertIn("/assets/imgs/logo-full-black-text.svg", text)
            self.assertIn("logo-full-white-text.svg", text)
            self.assertIn('id="visitors"', text)
            self.assertIn('id="browsers"', text)
            self.assertIn('id="clients"', text)
            self.assertIn("AhrefsBot", text)
            self.assertIn("Ashburn", text)
            self.assertNotIn("<script>alert", text)
            self.assertIn("&lt;script&gt;", text)
            self.assertTrue((Path(tmp) / "out" / "visitors.csv").is_file())
            self.assertTrue((Path(tmp) / "out" / "data.json").is_file())
            self.assertIn('id="main-content"', text)
            self.assertIn('class="dd-g panel-grid"', text)
            self.assertNotIn('class="dd-u-1-1 dd-u-lg-12-24"', text)
            self.assertIn('data-label="Visitor IPs, scrollable"', text)


class TestGeoDefault(unittest.TestCase):
    def test_cli_default_is_off(self):
        args = parse_args(["access.log"])
        self.assertFalse(args.geo)
        self.assertFalse(args.no_geo)

    def test_default_run_does_not_call_lookup(self):
        with tempfile.TemporaryDirectory() as raw:
            tmp = Path(raw)
            log = tmp / "access.log"
            log.write_text(BROWSER, encoding="utf-8")
            with mock.patch("run_log_analyzer.lookup_ips") as lookup:
                rc = main([str(log), "--output-dir", str(tmp / "out")])
            self.assertEqual(rc, 0)
            lookup.assert_not_called()

    def test_no_geo_is_compatible_noop(self):
        with tempfile.TemporaryDirectory() as raw:
            tmp = Path(raw)
            log = tmp / "access.log"
            log.write_text(BROWSER, encoding="utf-8")
            with mock.patch("run_log_analyzer.lookup_ips") as lookup:
                rc = main([str(log), "--no-geo", "--output-dir", str(tmp / "out")])
            self.assertEqual(rc, 0)
            lookup.assert_not_called()

    def test_geo_flag_opts_in(self):
        with tempfile.TemporaryDirectory() as raw:
            tmp = Path(raw)
            log = tmp / "access.log"
            log.write_text(BROWSER, encoding="utf-8")
            stub = {"198.51.100.4": {"country": "Testland", "as": "AS0"}}
            with mock.patch("run_log_analyzer.lookup_ips", return_value=stub) as lookup:
                rc = main([str(log), "--geo", "--output-dir", str(tmp / "out")])
            self.assertEqual(rc, 0)
            lookup.assert_called_once()

    def test_help_documents_cleartext_http(self):
        import io
        from contextlib import redirect_stdout
        buf = io.StringIO()
        with self.assertRaises(SystemExit):
            with redirect_stdout(buf):
                parse_args(["--help"])
        text = buf.getvalue()
        self.assertIn("unencrypted HTTP", text)
        self.assertIn("no HTTPS", text)



if __name__ == "__main__":
    unittest.main()
