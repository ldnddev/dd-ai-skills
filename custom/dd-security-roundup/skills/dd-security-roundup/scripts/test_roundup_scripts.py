"""Offline tests for the dd-security-roundup helper scripts. No network."""

import json
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

import kev_window
import linkcheck
import nvd_window
import roundup_common as rc
import style_check
import wp_org_lookup


class WindowTests(unittest.TestCase):
    def test_winter_window_is_utc_minus_six(self):
        s, e = rc.window_bounds("2026-11-30", "2026-12-07", "America/Chicago", 6)
        self.assertEqual(rc.to_nvd_utc(s), "2026-11-30T12:00:00.000Z")
        self.assertEqual(rc.to_nvd_utc(e), "2026-12-07T12:00:00.000Z")

    def test_summer_window_follows_daylight_saving(self):
        s, _ = rc.window_bounds("2026-07-06", "2026-07-13", "America/Chicago", 6)
        self.assertEqual(rc.to_nvd_utc(s), "2026-07-06T11:00:00.000Z")

    def test_end_must_follow_start(self):
        with self.assertRaises(ValueError):
            rc.window_bounds("2026-12-07", "2026-12-07", "America/Chicago", 6)


class FetchTests(unittest.TestCase):
    def test_refuses_http_and_unlisted_hosts_and_credentials(self):
        for url in ("http://services.nvd.nist.gov/x", "https://example.com/x", "https://user:pw@services.nvd.nist.gov/x"):
            with self.assertRaises(rc.FetchError):
                rc.fetch(url, ["services.nvd.nist.gov"])

    def test_private_hosts_are_not_public(self):
        for host in ("localhost", "127.0.0.1", "10.0.0.5", "169.254.169.254", "[::1]", "a.localhost", ""):
            self.assertFalse(rc.is_public_host(host), host)

    def test_public_names_pass_without_dns(self):
        self.assertTrue(rc.is_public_host("www.php.net"))
        self.assertTrue(rc.is_public_host("93.184.216.34"))


class NvdTests(unittest.TestCase):
    def setUp(self):
        self.s, self.e = rc.window_bounds("2026-11-30", "2026-12-07", "America/Chicago", 6)

    def test_params_published_keyword(self):
        p = nvd_window.build_params(self.s, self.e, "published", "WordPress", None)
        self.assertEqual(p["pubStartDate"], "2026-11-30T12:00:00.000Z")
        self.assertEqual(p["keywordSearch"], "WordPress")

    def test_params_modified_cpe(self):
        p = nvd_window.build_params(self.s, self.e, "modified", None, "cpe:2.3:a:php:php")
        self.assertIn("lastModStartDate", p)
        self.assertEqual(p["virtualMatchString"], "cpe:2.3:a:php:php")

    def test_needs_exactly_one_filter(self):
        with self.assertRaises(ValueError):
            nvd_window.build_params(self.s, self.e, "published", None, None)
        with self.assertRaises(ValueError):
            nvd_window.build_params(self.s, self.e, "published", "a", "b")

    def test_range_over_120_days_refused(self):
        s, e = rc.window_bounds("2026-01-01", "2026-06-01", "America/Chicago", 6)
        with self.assertRaises(ValueError):
            nvd_window.build_params(s, e, "published", "x", None)

    def test_paging_collects_all_pages(self):
        pages = [
            {"totalResults": 3, "resultsPerPage": 2, "vulnerabilities": [1, 2]},
            {"totalResults": 3, "resultsPerPage": 1, "vulnerabilities": [3]},
        ]
        replies = iter([(200, json.dumps(x).encode()) for x in pages])
        with mock.patch.object(rc, "fetch", side_effect=lambda *a, **k: next(replies)):
            out = nvd_window.fetch_all({"keywordSearch": "x"}, pause=0)
        self.assertEqual(out, [1, 2, 3])


class KevTests(unittest.TestCase):
    CAT = {"vulnerabilities": [
        {"cveID": "CVE-1", "vendorProject": "Drupal", "product": "Core", "shortDescription": "x", "dateAdded": "2026-12-01"},
        {"cveID": "CVE-2", "vendorProject": "Other", "product": "Thing", "shortDescription": "y", "dateAdded": "2026-12-02"},
        {"cveID": "CVE-3", "vendorProject": "Drupal", "product": "Core", "shortDescription": "z", "dateAdded": "2026-10-01"},
    ]}

    def test_window_and_keyword(self):
        hits = kev_window.filter_kev(self.CAT, date(2026, 11, 30), date(2026, 12, 7), ["drupal"], [])
        self.assertEqual([h["cveID"] for h in hits], ["CVE-1"])

    def test_cve_lookup_ignores_dates(self):
        hits = kev_window.filter_kev(self.CAT, None, None, [], ["cve-3"])
        self.assertEqual([h["cveID"] for h in hits], ["CVE-3"])


class WpOrgTests(unittest.TestCase):
    def test_url_encodes_brackets(self):
        url = wp_org_lookup.build_url("kubio", "plugin")
        self.assertNotIn("[", url)
        self.assertIn("request%5Bslug%5D=kubio", url)

    def test_ok_closed_and_missing(self):
        ok = wp_org_lookup.summarize(
            {"name": "A &amp; B", "active_installs": 100000, "version": "2.0", "versions": {"1.9": "u", "trunk": "u", "1.10": "u"},
             "sections": {"changelog": "<p>Fixed &lt;XSS&gt;</p>"}}, 8, 900)
        self.assertEqual(ok["status"], "ok")
        self.assertEqual(ok["name"], "A & B")
        self.assertEqual(ok["recent_versions"], ["1.9", "1.10"])
        self.assertEqual(ok["changelog_snippet"], "Fixed <XSS>")
        self.assertEqual(wp_org_lookup.summarize({"error": "closed"}, 8, 9)["status"], "closed")
        self.assertEqual(wp_org_lookup.summarize({"error": "Plugin not found."}, 8, 9)["status"], "not_found")


class LinkcheckTests(unittest.TestCase):
    def test_extracts_html_markdown_and_bare_links(self):
        text = '<a href="https://a.example/x?a=1&amp;b=2">a</a> [b](https://b.example/y) see https://c.example/z.'
        self.assertEqual(linkcheck.extract_links(text),
                         ["https://a.example/x?a=1&b=2", "https://b.example/y", "https://c.example/z"])

    def test_challenge_links_are_kept_not_dead(self):
        self.assertEqual(linkcheck.classify(202, 0, "")[0], "bot_challenge")
        self.assertEqual(linkcheck.classify(200, 3038, "<title>Client Challenge</title>")[0], "bot_challenge")

    def test_dead_ok_error(self):
        self.assertEqual(linkcheck.classify(404, 10, "")[0], "dead")
        self.assertEqual(linkcheck.classify(200, 10, "<title>Page not found | Site</title>")[0], "dead")
        self.assertEqual(linkcheck.classify(200, 99, "<title>CVE-2026-1404 advisory</title>")[0], "ok")
        self.assertEqual(linkcheck.classify(500, 10, "oops")[0], "error")

    def test_private_hosts_skipped(self):
        opener = mock.Mock()
        r = linkcheck.check("http://127.0.0.1/x", opener, 5)
        self.assertEqual(r["verdict"], "skipped")
        opener.open.assert_not_called()


class StyleTests(unittest.TestCase):
    def test_dashes_are_errors_and_curly_quotes_warnings(self):
        errors, warnings = style_check.scan("a\u2014b\nc\u2013d\n\u201cq\u201d ok - fine")
        self.assertEqual([n for n, _ in errors], [1, 2])
        self.assertEqual(len(warnings), 2)

    def test_clean_text(self):
        self.assertEqual(style_check.scan("plain ascii - text"), ([], []))

    def test_main_exit_codes(self):
        with tempfile.TemporaryDirectory() as d:
            bad, good = Path(d, "bad.md"), Path(d, "good.md")
            bad.write_text("x\u2014y")
            good.write_text("x - y")
            self.assertEqual(style_check.main([str(bad)]), 1)
            self.assertEqual(style_check.main([str(good)]), 0)


if __name__ == "__main__":
    unittest.main()
