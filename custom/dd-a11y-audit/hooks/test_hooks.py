#!/usr/bin/env python3
"""Regression tests for dd-a11y hooks: no eval injection, shellcheck-clean."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HOOKS = Path(__file__).resolve().parent
ENFORCE = HOOKS / "a11y-enforce-edit.sh"
MARK = HOOKS / "a11y-mark-reviewed.sh"
EVAL = HOOKS / "a11y-team-eval.sh"


def run_hook(script: Path, payload: dict, extra_env: dict | None = None, cwd: Path | None = None):
    env = os.environ.copy()
    if extra_env:
        env.update(extra_env)
    return subprocess.run(
        ["bash", str(script)],
        input=json.dumps(payload),
        text=True,
        capture_output=True,
        cwd=str(cwd or HOOKS),
        env=env,
        check=False,
    )


class HookSecurityTests(unittest.TestCase):
    def test_malicious_filename_does_not_inject(self):
        with tempfile.TemporaryDirectory() as raw:
            tmp = Path(raw)
            sentinel = tmp / "pwned"
            # Classic bash-eval payload: a single quote that would close repr() quoting.
            evil = f"'; touch {sentinel} ; echo 'foo.jsx"
            proc = run_hook(
                ENFORCE,
                {"tool_input": {"file_path": evil}, "session_id": "sess-1"},
            )
            self.assertFalse(sentinel.exists(), "hook executed injected shell from file_path")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("permissionDecision", proc.stdout)
            self.assertIn("deny", proc.stdout)
            # The payload path is treated as a UI file (.jsx); basename should appear escaped in JSON
            data = json.loads(proc.stdout)
            reason = data["hookSpecificOutput"]["permissionDecisionReason"]
            self.assertIn("foo.jsx", reason)

    def test_mixed_quotes_in_path_and_session_do_not_inject(self):
        with tempfile.TemporaryDirectory() as raw:
            tmp = Path(raw)
            sentinel = tmp / "pwned2"
            evil_path = f"'\"; touch {sentinel} ; echo \"bar.tsx"
            evil_session = f"abc'; touch {sentinel} ; echo 'xyz"
            proc = run_hook(
                ENFORCE,
                {"tool_input": {"file_path": evil_path}, "session_id": evil_session},
            )
            self.assertFalse(sentinel.exists(), "hook executed injected shell from mixed quotes")
            self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_non_ui_file_is_a_no_op(self):
        proc = run_hook(
            ENFORCE,
            {"tool_input": {"file_path": "src/util.py"}, "session_id": "s"},
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout.strip(), "")

    def test_mark_reviewed_malicious_session_does_not_inject(self):
        with tempfile.TemporaryDirectory() as raw:
            tmp = Path(raw)
            sentinel = tmp / "pwned3"
            evil = f"'; touch {sentinel} ; echo '"
            proc = run_hook(
                MARK,
                {
                    "tool_input": {"subagent_type": "dd-a11y:accessibility-lead"},
                    "session_id": evil,
                },
            )
            self.assertFalse(sentinel.exists(), "mark-reviewed executed injected shell")
            self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_team_eval_is_advisory_not_mandatory(self):
        text = EVAL.read_text(encoding="utf-8")
        self.assertNotIn("MANDATORY", text)
        self.assertNotIn("NON-OPTIONAL", text)
        self.assertNotIn("do not wait for the user", text)
        self.assertIn("SUGGESTION", text)
        self.assertIn("not an order", text)

    def test_hooks_contain_no_eval(self):
        for name in ("a11y-enforce-edit.sh", "a11y-mark-reviewed.sh"):
            src = (HOOKS / name).read_text(encoding="utf-8")
            self.assertNotIn("eval ", src)
            self.assertNotIn("eval \"", src)

    def test_shellcheck_clean(self):
        shellcheck = shutil.which("shellcheck")
        if not shellcheck:
            self.skipTest("shellcheck not installed")
        scripts = [
            HOOKS / "a11y-enforce-edit.sh",
            HOOKS / "a11y-mark-reviewed.sh",
            HOOKS / "a11y-team-eval.sh",
            HOOKS / "bootstrap.sh",
        ]
        proc = subprocess.run(
            [shellcheck, "--severity=error", *[str(s) for s in scripts]],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_session_id_cannot_escape_tmp(self):
        from hook_session import marker_path

        evil = "../escaped-a11y-session"
        escaped = Path("/tmp/escaped-a11y-session")
        if escaped.exists():
            escaped.unlink()
        proc = run_hook(
            MARK,
            {
                "tool_input": {"subagent_type": "dd-a11y:accessibility-lead"},
                "session_id": evil,
            },
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertFalse(escaped.exists(), "session_id path traversal wrote outside the marker name")
        marker = marker_path(evil)
        self.assertIsNotNone(marker)
        self.assertEqual(marker.resolve().parent, Path("/tmp").resolve())
        self.assertTrue(marker.is_file())
        # Enforce must use the same sanitized name so the review marker is found.
        allow = run_hook(
            ENFORCE,
            {"tool_input": {"file_path": "src/App.jsx"}, "session_id": evil},
        )
        self.assertEqual(allow.returncode, 0, allow.stderr)
        self.assertEqual(allow.stdout.strip(), "")
        if marker.exists():
            marker.unlink()



if __name__ == "__main__":
    sys.exit(unittest.main())
