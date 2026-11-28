#!/usr/bin/env python3
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]


class TestUserAgent(unittest.TestCase):
    def test_fetch_page_uses_ldnddev_ua(self):
        src = (ROOT / "skills/dd-seo/scripts/fetch_page.py").read_text()
        self.assertNotIn("AgriciDaniel", src)
        self.assertNotIn("claude-seo", src)
        self.assertIn("dd-seo/", src)
        self.assertIn("https://ldnddev.com", src)

    def test_skill_md_has_no_pentest_conda(self):
        text = (ROOT / "skills/dd-seo/SKILL.md").read_text()
        self.assertNotIn("conda activate pentest", text)
        self.assertNotIn("pentest", text)


if __name__ == "__main__":
    unittest.main()
