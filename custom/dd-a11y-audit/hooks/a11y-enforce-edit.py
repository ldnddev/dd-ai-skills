#!/usr/bin/env python3
"""PreToolUse hook: deny Edit/Write on UI files until accessibility-lead is consulted.

Reads Claude hook JSON from stdin. Does not eval or interpolate values into a shell.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from hook_session import marker_path

UI_SUFFIXES = (
    ".jsx", ".tsx", ".vue", ".svelte", ".astro", ".html", ".ejs", ".hbs",
    ".leaf", ".erb", ".jinja", ".twig", ".blade.php",
    ".css", ".scss", ".less", ".sass",
)
UI_DIR_NAMES = {"components", "pages", "views", "layouts", "templates"}
JS_SUFFIXES = {".ts", ".js"}


def _load() -> dict:
    try:
        data = json.load(sys.stdin)
    except (json.JSONDecodeError, OSError):
        return {}
    return data if isinstance(data, dict) else {}


def _as_str(value) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    return str(value)


def is_ui_path(file_path: str) -> bool:
    if not file_path:
        return False
    lower = file_path.lower()
    if lower.endswith(UI_SUFFIXES):
        return True
    path = Path(file_path)
    if path.suffix.lower() in JS_SUFFIXES:
        parts = {p.lower() for p in path.parts}
        if parts & UI_DIR_NAMES:
            return True
    return False


def main() -> int:
    data = _load()
    tool_input = data.get("tool_input")
    if not isinstance(tool_input, dict):
        tool_input = {}
    file_path = _as_str(tool_input.get("file_path"))
    session_id = _as_str(data.get("session_id"))

    if not is_ui_path(file_path):
        return 0

    if session_id:
        marker = marker_path(session_id)
        if marker is not None and marker.is_file():
            return 0

    basename = Path(file_path).name
    payload = {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": (
                f"BLOCKED: Cannot edit UI file '{basename}' without accessibility review. "
                "You MUST first delegate to dd-a11y:accessibility-lead using the Agent tool "
                "(subagent_type: 'dd-a11y:accessibility-lead'). After the accessibility review "
                "completes, this file will be unblocked automatically."
            ),
        }
    }
    json.dump(payload, sys.stdout)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
