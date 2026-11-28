#!/usr/bin/env python3
"""GTM container ID is a placeholder; the old ldnddev ID must not remain."""
from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]  # plugin root custom/dd-framework
JS = ROOT / "skills/dd-framework/assets/source/js/components/_dd_cookie_consent.js"
PLACEHOLDER = "GTM-XXXXXXX"
RETIRED = "GTM-T6QJCMC"


class TestCookieConsentGtm(unittest.TestCase):
    def test_no_retired_container_id(self):
        repo = ROOT.parents[1]  # repository root
        hits = []
        skip = {"node_modules", ".git", "_vendor"}
        for path in repo.rglob("*"):
            if not path.is_file():
                continue
            if any(part in skip for part in path.parts):
                continue
            if path.name == "test_cookie_consent_gtm.py":
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            if RETIRED in text:
                hits.append(str(path.relative_to(repo)))
        self.assertEqual(hits, [], f"{RETIRED} still present in: {hits}")

    def test_placeholder_and_skip_load(self):
        src = JS.read_text(encoding="utf-8")
        self.assertIn(f"DD_GTM_CONTAINER_ID = '{PLACEHOLDER}'", src)
        self.assertIn("DD_GTM_PLACEHOLDER_ID", src)
        self.assertIn("ddGtmIdIsPlaceholder", src)
        # Early return must come before the GTM script is injected
        skip_at = src.find("if (ddGtmIdIsPlaceholder(DD_GTM_CONTAINER_ID))")
        load_at = src.find("googletagmanager.com")
        self.assertGreater(skip_at, 0)
        self.assertGreater(load_at, skip_at)
        ret_at = src.find("return;", skip_at)
        self.assertGreater(ret_at, skip_at)
        self.assertLess(ret_at, load_at)


if __name__ == "__main__":
    unittest.main()
