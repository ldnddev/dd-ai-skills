#!/usr/bin/env python3
"""axe-core is pinned in package.json + lockfile; default path does not hit npm."""
from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

import axe_audit  # noqa: E402

EXACT = re.compile(r"^\d+\.\d+\.\d+$")
PINNED = ("axe-core", "@axe-core/playwright")


def _lock_version(lock: dict, package: str) -> str | None:
    packages = lock.get("packages") or {}
    key = f"node_modules/{package}"
    if key in packages:
        return packages[key].get("version")
    deps = lock.get("dependencies") or {}
    if package in deps:
        return deps[package].get("version")
    return None


class TestAxePin(unittest.TestCase):
    def test_package_json_uses_exact_versions(self):
        pkg = json.loads((ROOT / "package.json").read_text())
        deps = pkg["dependencies"]
        for name in PINNED:
            ver = deps[name]
            self.assertRegex(ver, EXACT, f"{name} must be an exact x.y.z pin, got {ver!r}")

    def test_lockfile_matches_package_json(self):
        pkg = json.loads((ROOT / "package.json").read_text())
        lock = json.loads((ROOT / "package-lock.json").read_text())
        for name in PINNED:
            pinned = pkg["dependencies"][name]
            locked = _lock_version(lock, name)
            self.assertEqual(locked, pinned, f"{name}: package.json {pinned} != lockfile {locked}")

    def test_update_off_by_default(self):
        self.assertFalse(axe_audit.axe_update_requested(env={}))
        self.assertFalse(axe_audit.axe_update_requested(env={"DD_A11Y_SKIP_AXE_UPDATE": "1"}))
        self.assertTrue(axe_audit.axe_update_requested(env={"DD_A11Y_UPDATE_AXE": "1"}))

    def test_load_pinned_does_not_contact_npm(self):
        with mock.patch.object(axe_audit, "_npm_latest") as view:
            status = axe_audit.load_pinned_axe()
        view.assert_not_called()
        self.assertTrue(status.get("usable"))
        core, playwright = axe_audit.pinned_dependency_versions()
        self.assertEqual(status["pinned_axe_core"], core)
        self.assertEqual(status["pinned_axe_playwright"], playwright)
        self.assertIsNone(status.get("latest_axe_core"))

    def test_prepare_axe_does_not_call_ensure_latest_by_default(self):
        # --prepare-axe should load pins, not npm latest
        with mock.patch.object(axe_audit, "ensure_latest_axe") as latest:
            with mock.patch.object(axe_audit, "load_pinned_axe", return_value={"usable": True}) as pinned:
                with mock.patch.object(sys, "argv", ["axe_audit.py", "--prepare-axe"]):
                    with self.assertRaises(SystemExit) as caught:
                        axe_audit.main()
        self.assertEqual(caught.exception.code, 0)
        pinned.assert_called_once()
        latest.assert_not_called()


if __name__ == "__main__":
    sys.exit(0 if unittest.main(verbosity=2, exit=False).result.wasSuccessful() else 1)
