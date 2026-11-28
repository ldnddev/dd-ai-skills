#!/usr/bin/env python3
"""PostToolUse hook: record that accessibility-lead was consulted this session.

Reads Claude hook JSON from stdin. Does not eval or interpolate values into a shell.
"""
from __future__ import annotations

import json
import sys
from hook_session import marker_path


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


def main() -> int:
    data = _load()
    tool_input = data.get("tool_input")
    if not isinstance(tool_input, dict):
        tool_input = {}
    subagent = _as_str(tool_input.get("subagent_type"))
    session_id = _as_str(data.get("session_id"))
    if session_id and (
        "accessibility-lead" in subagent
        or "accessibility-agents:accessibility-lead" in subagent
    ):
        marker = marker_path(session_id)
        if marker is not None:
            marker.touch()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
