"""Offline tests for the dd-security-roundup helper scripts. No network."""

import json
import socket
import tempfile
import unittest
import urllib.error
import urllib.request
from datetime import date
from pathlib import Path
from unittest import mock

import kev_window
import linkcheck
import nvd_window
import roundup_common as rc
import style_check
import wp_org_lookup


def _addr(ip: str):
    return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, 0))]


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
        for host in ("localhost", "127.0.0.1", "10.0.0.5", "169.254.169.254", "[::1]", "a.localhost", "printer.local", ""):
            self.assertFalse(rc.is_public_host(host, rc.DNS_OFF), host)

    def test_public_names_pass_without_dns(self):
        self.assertTrue(rc.is_public_host("www.php.net", rc.DNS_OFF))
        self.assertTrue(rc.is_public_host("93.184.216.34", rc.DNS_OFF))


class HostLiteralTests(unittest.TestCase):
    """H1: alternate IP forms, trailing dots, IPv4-mapped IPv6, CGNAT. Offline only."""

    BLOCKED = (
        "2130706433",
        "0x7f000001",
        "0177.0.0.1",
        "127.1",
        "127.0.1",
        "0x7f.0.0.1",
        "0",
        "127.0.0.1.",
        "::ffff:127.0.0.1",
        "::ffff:169.254.169.254",
        "100.64.0.1",
        "100.127.255.254",
    )

    def test_alternate_and_mapped_literals_are_blocked(self):
        for host in self.BLOCKED:
            self.assertFalse(rc.is_public_host(host, rc.DNS_OFF), host)
            self.assertFalse(rc.is_public_host(host, rc.DNS_DEFAULT), host)
            self.assertFalse(rc.is_public_host(host, rc.DNS_STRICT), host)

    def test_public_ipv4_still_allowed(self):
        self.assertTrue(rc.is_public_host("8.8.8.8", rc.DNS_OFF))
        self.assertTrue(rc.is_public_host("8.8.8.8.", rc.DNS_OFF))

    def test_local_names_blocked_without_dns(self):
        with mock.patch.object(rc.socket, "getaddrinfo") as g:
            self.assertFalse(rc.is_public_host("foo.local", rc.DNS_DEFAULT))
            self.assertFalse(rc.is_public_host("foo.localhost", rc.DNS_DEFAULT))
            g.assert_not_called()


class DnsPolicyTests(unittest.TestCase):
    """M1: default resolves, sinkhole fallback, --strict-dns, --no-strict-dns."""

    def test_default_allows_name_when_every_answer_is_the_box_sinkhole(self):
        with mock.patch.object(rc.socket, "getaddrinfo", return_value=_addr("198.18.0.1")):
            self.assertTrue(rc.is_public_host("www.php.net", rc.DNS_DEFAULT))

    def test_default_rejects_name_when_any_answer_is_blocked(self):
        with mock.patch.object(rc.socket, "getaddrinfo", return_value=_addr("127.0.0.1")):
            self.assertFalse(rc.is_public_host("internal.example", rc.DNS_DEFAULT))
        mixed = _addr("93.184.216.34") + _addr("198.18.0.1")
        with mock.patch.object(rc.socket, "getaddrinfo", return_value=mixed):
            self.assertFalse(rc.is_public_host("mixed.example", rc.DNS_DEFAULT))

    def test_default_allows_name_with_a_public_answer(self):
        with mock.patch.object(rc.socket, "getaddrinfo", return_value=_addr("93.184.216.34")):
            self.assertTrue(rc.is_public_host("example.com", rc.DNS_DEFAULT))

    def test_strict_rejects_the_box_sinkhole(self):
        with mock.patch.object(rc.socket, "getaddrinfo", return_value=_addr("198.18.0.1")):
            self.assertFalse(rc.is_public_host("www.php.net", rc.DNS_STRICT))

    def test_off_does_not_resolve(self):
        with mock.patch.object(rc.socket, "getaddrinfo") as g:
            self.assertTrue(rc.is_public_host("www.php.net", rc.DNS_OFF))
            g.assert_not_called()

    def test_resolution_failure_is_rejected_when_dns_is_on(self):
        with mock.patch.object(rc.socket, "getaddrinfo", side_effect=socket.gaierror("nxdomain")):
            self.assertFalse(rc.is_public_host("no-such.example", rc.DNS_DEFAULT))
            self.assertFalse(rc.is_public_host("no-such.example", rc.DNS_STRICT))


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
        replies = iter([(200, json.dumps(x).encode(), {}) for x in pages])
        with mock.patch.object(rc, "fetch", side_effect=lambda *a, **k: next(replies)):
            with mock.patch.object(rc, "polite_sleep"):
                out = nvd_window.fetch_all({"keywordSearch": "x"}, pause=0)
        self.assertEqual(out, [1, 2, 3])

    def test_429_json_is_retried_not_accepted(self):
        empty = {"totalResults": 0, "resultsPerPage": 0, "vulnerabilities": []}
        ok = {"totalResults": 1, "resultsPerPage": 1, "vulnerabilities": [{"id": "CVE-1"}]}
        replies = [
            (429, json.dumps(empty).encode(), {"Retry-After": "2"}),
            (200, json.dumps(ok).encode(), {}),
        ]
        waits = []
        with mock.patch.object(rc, "fetch", side_effect=replies):
            with mock.patch.object(rc, "polite_sleep", side_effect=lambda s: waits.append(s)):
                out = nvd_window.fetch_all({"keywordSearch": "x"}, pause=7, retries=4)
        self.assertEqual(out, [{"id": "CVE-1"}])
        self.assertGreaterEqual(waits[0], 7)

    def test_retry_after_is_capped_and_not_below_backoff(self):
        self.assertEqual(nvd_window.retry_wait({"Retry-After": "2"}, 0, 7), 7)
        self.assertEqual(nvd_window.retry_wait({"Retry-After": "20"}, 0, 7), 20)
        self.assertEqual(nvd_window.retry_wait({"Retry-After": "120"}, 0, 7), 60)
        self.assertEqual(nvd_window.retry_wait({}, 1, 7), 14)

    def test_other_non_200_fails_immediately(self):
        with mock.patch.object(rc, "fetch", return_value=(404, b'{"error":1}', {})):
            with mock.patch.object(rc, "polite_sleep"):
                with self.assertRaises(rc.FetchError) as ctx:
                    nvd_window.fetch_all({"keywordSearch": "x"}, pause=0, retries=4)
        self.assertIn("404", str(ctx.exception))

    def test_retries_exhausted_on_429(self):
        with mock.patch.object(rc, "fetch", return_value=(429, b"{}", {"Retry-After": "1"})):
            with mock.patch.object(rc, "polite_sleep"):
                with self.assertRaises(rc.FetchError):
                    nvd_window.fetch_all({"keywordSearch": "x"}, pause=0, retries=2)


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
    def test_extracts_href_and_markdown_but_not_bare_urls(self):
        text = '<a href="https://a.example/x?a=1&amp;b=2">a</a> [b](https://b.example/y) see https://c.example/z.'
        self.assertEqual(
            linkcheck.extract_links(text),
            ["https://a.example/x?a=1&b=2", "https://b.example/y"],
        )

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
        r = linkcheck.check("http://127.0.0.1/x", opener, 5, rc.DNS_OFF)
        self.assertEqual(r["verdict"], "skipped")
        opener.open.assert_not_called()

    def test_alternate_loopback_literal_is_skipped(self):
        opener = mock.Mock()
        r = linkcheck.check("http://2130706433/x", opener, 5, rc.DNS_OFF)
        self.assertEqual(r["verdict"], "skipped")
        opener.open.assert_not_called()

    def test_redirect_to_alternate_loopback_is_refused(self):
        handler = linkcheck.PublicOnlyRedirect()
        handler.dns = rc.DNS_OFF
        req = urllib.request.Request("https://example.com/a")
        with self.assertRaises(urllib.error.URLError):
            handler.redirect_request(req, None, 302, "Found", {}, "https://127.1/secret")
        with self.assertRaises(urllib.error.URLError):
            handler.redirect_request(req, None, 302, "Found", {}, "https://2130706433/secret")

    def test_userinfo_is_skipped_and_redacted(self):
        opener = mock.Mock()
        r = linkcheck.check("https://user:token@example.com/path", opener, 5, rc.DNS_OFF)
        self.assertEqual(r["verdict"], "skipped")
        self.assertEqual(r["url"], "https://example.com/path")
        self.assertNotIn("token", json.dumps(r))
        self.assertNotIn("user", r["url"])
        opener.open.assert_not_called()

    def test_redirect_with_userinfo_is_refused(self):
        handler = linkcheck.PublicOnlyRedirect()
        handler.dns = rc.DNS_OFF
        req = urllib.request.Request("https://example.com/a")
        with self.assertRaises(urllib.error.URLError) as ctx:
            handler.redirect_request(req, None, 302, "Found", {}, "https://user:token@example.com/b")
        self.assertIn("credentials", str(ctx.exception).lower())

    def test_redact_url_strips_userinfo_only(self):
        self.assertEqual(
            linkcheck.redact_url("https://user:token@example.com:8443/p?q=1"),
            "https://example.com:8443/p?q=1",
        )
        self.assertEqual(linkcheck.redact_url("https://example.com/p"), "https://example.com/p")

    def test_wpscan_hosts_are_detected(self):
        for host in ("wpscan.com", "www.wpscan.com", "enterprise-data.wpscan.com", "WPSCAN.COM.", "api.wpscan.com"):
            self.assertTrue(linkcheck.is_wpscan_host(host), host)
        for host in ("example.com", "notwpscan.com", "wpscan.com.evil.example", "wpscan.org", "wordpress.org", ""):
            self.assertFalse(linkcheck.is_wpscan_host(host), host)

    def test_wpscan_urls_are_skipped_without_fetch(self):
        opener = mock.Mock()
        urls = (
            "https://wpscan.com/wordpresses/",
            "https://www.wpscan.com/vulnerability/abc/",
            "https://enterprise-data.wpscan.com/plugins.json.gz",
        )
        for url in urls:
            r = linkcheck.check(url, opener, 5, rc.DNS_OFF)
            self.assertEqual(r["verdict"], "skipped", url)
            self.assertEqual(r["title"], "skipped (WPScan terms)")
            self.assertEqual(r["url"], url)
            self.assertIsNone(r["code"])
        opener.open.assert_not_called()

    def test_redirect_to_wpscan_is_refused(self):
        handler = linkcheck.PublicOnlyRedirect()
        handler.dns = rc.DNS_OFF
        req = urllib.request.Request("https://example.com/a")
        with self.assertRaises(urllib.error.URLError) as ctx:
            handler.redirect_request(req, None, 302, "Found", {}, "https://wpscan.com/wordpresses/")
        self.assertIn("wpscan", str(ctx.exception).lower())

    def test_wpscan_redirect_error_is_skipped_not_error(self):
        opener = mock.Mock()
        opener.open.side_effect = urllib.error.URLError("redirect to WPScan refused")
        r = linkcheck.check("https://example.com/via", opener, 5, rc.DNS_OFF)
        self.assertEqual(r["verdict"], "skipped")
        self.assertEqual(r["title"], "skipped (WPScan terms)")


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
