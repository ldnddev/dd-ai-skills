#!/usr/bin/env python3
"""Screenshot output must stay inside the current working directory."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "dd-seo" / "scripts"
sys.path.insert(0, str(SCRIPTS))

from capture_screenshot import resolve_contained_output_dir  # noqa: E402


class TestContainedOutputDir(unittest.TestCase):
    def test_relative_dir_inside_cwd_is_ok(self):
        with tempfile.TemporaryDirectory() as raw:
            cwd = Path(raw).resolve()
            resolved = resolve_contained_output_dir("screenshots", cwd=cwd)
            self.assertEqual(resolved, cwd / "screenshots")
            self.assertTrue(resolved.is_relative_to(cwd))

    def test_absolute_dir_inside_cwd_is_ok(self):
        with tempfile.TemporaryDirectory() as raw:
            cwd = Path(raw).resolve()
            dest = cwd / "out"
            resolved = resolve_contained_output_dir(str(dest), cwd=cwd)
            self.assertEqual(resolved, dest)

    def test_parent_traversal_is_rejected(self):
        with tempfile.TemporaryDirectory() as raw:
            cwd = Path(raw).resolve()
            with self.assertRaises(ValueError):
                resolve_contained_output_dir("../outside", cwd=cwd)
            with self.assertRaises(ValueError):
                resolve_contained_output_dir(str(cwd / ".." / "outside"), cwd=cwd)

    def test_home_is_not_allowed(self):
        with tempfile.TemporaryDirectory() as raw:
            cwd = Path(raw).resolve()
            home = Path.home().resolve()
            if home == cwd or cwd.is_relative_to(home) and home == cwd:
                self.skipTest("cwd is home")
            with self.assertRaises(ValueError):
                resolve_contained_output_dir(str(home), cwd=cwd)
            with self.assertRaises(ValueError):
                resolve_contained_output_dir(str(home / "dd-seo-screenshots"), cwd=cwd)
            with self.assertRaises(ValueError):
                resolve_contained_output_dir("~/dd-seo-screenshots", cwd=cwd)

    def test_prefix_spoof_is_rejected(self):
        """A path that merely starts with the cwd string must not pass."""
        with tempfile.TemporaryDirectory() as raw:
            cwd = Path(raw).resolve()
            spoof = Path(str(cwd) + "-evil")
            spoof.mkdir()
            try:
                with self.assertRaises(ValueError):
                    resolve_contained_output_dir(str(spoof), cwd=cwd)
            finally:
                spoof.rmdir()


if __name__ == "__main__":
    unittest.main()
