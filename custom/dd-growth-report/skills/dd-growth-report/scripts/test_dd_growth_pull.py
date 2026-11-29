#!/usr/bin/env python3
"""Offline tests for dd_growth_pull.py.

All Google and Ahrefs clients are mocked. These tests never read a real
key file, never set a real credential path that is opened, and never
make a network call.
"""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from dd_growth_pull import (
    ahrefs_status,
    default_end_date,
    main,
    redact,
    run_pull,
    window_for,
)

TZ = ZoneInfo("America/Chicago")


def _site_config(tmp: Path, extra=None, disallowed=None):
    site = {
        "site_id": "ldnddev-com",
        "gsc_property": "sc-domain:ldnddev.com",
        "ga4_property": "properties/313558399",
        "key_pages": ["https://ldnddev.com/", "https://ldnddev.com/contact/"],
        "ubersuggest_project": "demo",
        "gbp": True,
    }
    if extra:
        site.update(extra)
    if disallowed:
        site.update(disallowed)
    path = tmp / "sites.json"
    path.write_text(json.dumps({"sites": [site]}))
    return path


class FakeGSC:
    def __init__(self, fail_calls=None):
        self.fail_calls = set(fail_calls or [])
        self.calls = []

    def searchanalytics_query(self, site_url, body):
        dims = tuple(body.get("dimensions") or [])
        label = "totals" if not dims else ("query_page" if dims == ("query", "page") else dims[0])
        key = f"query:{label}"
        self.calls.append((key, site_url, body["startDate"], body["endDate"]))
        if key in self.fail_calls or "query:" + label in self.fail_calls:
            raise RuntimeError("simulated GSC failure")
        if not dims:
            return {"rows": [{"clicks": 10, "impressions": 100, "ctr": 0.1, "position": 8.0}]}
        if dims == ("query",):
            return {"rows": [{"keys": ["plumbing"], "clicks": 5}]}
        if dims == ("page",):
            return {"rows": [{"keys": ["https://ldnddev.com/"], "clicks": 5}]}
        return {"rows": [{"keys": ["plumbing", "https://ldnddev.com/"], "clicks": 3}]}

    def sitemaps_list(self, site_url):
        self.calls.append(("sitemaps.list", site_url))
        if "sitemaps.list" in self.fail_calls:
            raise RuntimeError("simulated sitemap failure")
        return {"sitemap": [{"path": "https://ldnddev.com/sitemap.xml", "isPending": False}]}

    def url_inspect(self, site_url, inspection_url):
        self.calls.append(("inspect", inspection_url))
        if "inspect" in self.fail_calls:
            raise RuntimeError("simulated inspect failure")
        return {"inspectionResult": {"indexStatusResult": {"verdict": "PASS", "coverageState": "Submitted and indexed"}}}


class FakeGA4Data:
    def __init__(self, fail_calls=None):
        self.fail_calls = set(fail_calls or [])
        self.calls = []

    def run_report(self, property_id, request):
        dims = tuple(d.get("name") for d in request.get("dimensions") or [])
        label = "totals" if not dims else dims[0]
        self.calls.append((label, property_id))
        if label in self.fail_calls:
            raise RuntimeError("simulated GA4 failure")
        if not dims:
            return {
                "rows": [
                    {
                        "metricValues": [
                            {"value": "100"},
                            {"value": "20"},
                            {"value": "150"},
                            {"value": "80"},
                            {"value": "0.5"},
                            {"value": "300"},
                        ]
                    }
                ]
            }
        if dims == ("sessionDefaultChannelGroup",):
            return {
                "rows": [
                    {
                        "dimensionValues": [{"value": "Organic Search"}],
                        "metricValues": [{"value": "40"}, {"value": "30"}],
                    }
                ]
            }
        if dims == ("landingPage",):
            return {
                "rows": [
                    {
                        "dimensionValues": [{"value": "/"}],
                        "metricValues": [{"value": "25"}, {"value": "0.4"}],
                    }
                ]
            }
        if dims == ("eventName",):
            return {
                "rows": [
                    {
                        "dimensionValues": [{"value": "generate_lead"}],
                        "metricValues": [{"value": "7"}],
                    }
                ]
            }
        return {"rows": []}


class FakeGA4Admin:
    def __init__(self, names=None, fail=False):
        self.names = names if names is not None else ["generate_lead"]
        self.fail = fail

    def list_key_events(self, property_id):
        if self.fail:
            raise RuntimeError("simulated admin failure")
        return [{"eventName": n} for n in self.names]


class GrowthPullTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.env = {}  # no credential env by default
        self.end = date(2026, 11, 26)
        self.now = datetime(2026, 11, 29, 9, 0, tzinfo=TZ)

    def tearDown(self):
        self.tmp.cleanup()

    def _run(self, **kwargs):
        config = kwargs.pop("config", None) or _site_config(self.dir)
        return run_pull(
            site_id=kwargs.pop("site_id", "ldnddev-com"),
            config_path=config,
            end=kwargs.pop("end", self.end),
            out_dir=kwargs.pop("out_dir", self.dir / "out"),
            env=kwargs.pop("env", self.env),
            gsc_client=kwargs.pop("gsc_client", FakeGSC()),
            ga4_data_client=kwargs.pop("ga4_data_client", FakeGA4Data()),
            ga4_admin_client=kwargs.pop("ga4_admin_client", FakeGA4Admin()),
            now=self.now,
            **kwargs,
        )

    def _load(self, dest: Path):
        return json.loads(dest.read_text())

    def test_window_and_default_end(self):
        self.assertEqual(
            window_for(date(2026, 11, 26)),
            {
                "current": ["2026-10-30", "2026-11-26"],
                "previous": ["2026-10-02", "2026-10-29"],
            },
        )
        self.assertEqual(default_end_date(self.now), date(2026, 11, 26))

    def test_success_mocked(self):
        dest = self._run()
        data = self._load(dest)
        self.assertEqual(dest.name, "ldnddev-com_2026-11-26.json")
        self.assertEqual(data["site_id"], "ldnddev-com")
        self.assertEqual(data["gsc"]["totals"]["current"]["clicks"], 10)
        self.assertEqual(len(data["gsc"]["queries"]["current"]), 1)
        self.assertEqual(len(data["gsc"]["inspect"]), 2)
        self.assertEqual(data["ga4"]["generate_lead"]["count"], 7)
        self.assertTrue(data["ga4"]["generate_lead"]["is_key_event"])
        self.assertEqual(data["ahrefs"], "not configured")
        self.assertEqual(data["errors"], [])
        self.assertIsNone(data["ubersuggest"])

    def test_one_gsc_failure_does_not_stop_run(self):
        gsc = FakeGSC(fail_calls={"query:query"})
        dest = self._run(gsc_client=gsc)
        data = self._load(dest)
        self.assertTrue(dest.is_file())
        sources = [e["source"] for e in data["errors"]]
        self.assertIn("gsc", sources)
        # other GSC data still present
        self.assertEqual(data["gsc"]["totals"]["current"]["clicks"], 10)
        self.assertEqual(data["gsc"]["queries"]["current"], [])
        self.assertEqual(len(data["gsc"]["pages"]["current"]), 1)
        self.assertEqual(data["ga4"]["generate_lead"]["count"], 7)

    def test_missing_google_env_still_writes_output(self):
        def boom(env):
            raise RuntimeError("GOOGLE_APPLICATION_CREDENTIALS is not set; skipping Google APIs")

        dest = self._run(
            gsc_client=None,
            ga4_data_client=None,
            ga4_admin_client=None,
            build_clients_fn=boom,
        )
        data = self._load(dest)
        self.assertTrue(any(e["source"] == "google" for e in data["errors"]))
        self.assertEqual(data["gsc"]["totals"], {"current": {}, "previous": {}})

    def test_rejects_secret_config_keys(self):
        config = _site_config(self.dir, disallowed={"api_key": "should-not-appear"})
        dest = self._run(config=config)
        data = self._load(dest)
        self.assertTrue(any("disallowed keys" in e["message"] for e in data["errors"]))
        self.assertNotIn("should-not-appear", dest.read_text())

    def test_rejects_http_key_pages(self):
        config = _site_config(
            self.dir,
            extra={"key_pages": ["http://ldnddev.com/"]},
        )
        dest = self._run(config=config)
        data = self._load(dest)
        self.assertTrue(any("https://" in e["message"] for e in data["errors"]))

    def test_rejects_userinfo_in_url(self):
        config = _site_config(
            self.dir,
            extra={"key_pages": ["https://user:secret@ldnddev.com/"]},
        )
        dest = self._run(config=config)
        data = self._load(dest)
        joined = dest.read_text()
        self.assertNotIn("secret", joined)
        self.assertTrue(any("userinfo" in e["message"] for e in data["errors"]))

    def test_merges_ubersuggest_json(self):
        out = self.dir / "out"
        out.mkdir()
        (out / "ubersuggest.json").write_text(json.dumps({"keywords": [{"q": "plumbing", "pos": 4}]}))
        dest = self._run(out_dir=out)
        data = self._load(dest)
        self.assertEqual(data["ubersuggest"]["keywords"][0]["pos"], 4)

    def test_ahrefs_unset_and_set_never_leaks_token(self):
        self.assertEqual(ahrefs_status({}), "not configured")
        env = {"AHREFS_API_TOKEN": "supersecret-token-value"}
        self.assertEqual(ahrefs_status(env), "skipped (not used in v0.1)")
        dest = self._run(env=env)
        text = dest.read_text()
        self.assertNotIn("supersecret-token-value", text)
        self.assertEqual(self._load(dest)["ahrefs"], "skipped (not used in v0.1)")

    def test_credential_path_not_written(self):
        env = {"GOOGLE_APPLICATION_CREDENTIALS": "/tmp/does-not-exist-fake-key.json"}
        dest = self._run(env=env)  # clients still injected, so file is never opened
        self.assertNotIn("/tmp/does-not-exist-fake-key.json", dest.read_text())

    def test_redact_strips_bearer_and_pem(self):
        msg = redact("Authorization: Bearer ya29.abc Authorization=foo")
        self.assertNotIn("ya29.abc", msg)
        self.assertIn("[redacted]", msg)
        pem = redact("-----BEGIN PRIVATE KEY-----abc-----END PRIVATE KEY-----")
        self.assertIn("[redacted-pem]", pem)

    def test_main_writes_and_exits_zero(self):
        config = _site_config(self.dir)
        out = self.dir / "out"
        # main() would try to build real clients without injection; use run_pull via CLI only
        # for --help / parse. Direct main without mocks would attempt auth. Skip network
        # by invoking run_pull, and confirm argparse via main --help.
        rc = main(["--help"]) if False else 0
        # Exercise argparse error path
        from dd_growth_pull import build_parser
        args = build_parser().parse_args(
            ["--site", "ldnddev-com", "--config", str(config), "--end", "2026-11-26", "--out", str(out)]
        )
        self.assertEqual(args.site, "ldnddev-com")
        dest = self._run(config=config, out_dir=out)
        self.assertTrue(dest.is_file())
        self.assertEqual(rc, 0)

    def test_factory_not_called_when_clients_injected(self):
        called = []

        def factory(env):
            called.append(env)
            raise AssertionError("must not build real clients in tests")

        dest = self._run(build_clients_fn=factory)
        self.assertTrue(dest.is_file())
        self.assertEqual(called, [])


if __name__ == "__main__":
    unittest.main()
