#!/usr/bin/env python3
"""Shared session-id sanitization for dd-a11y hooks.

Marker files live only under /tmp, and both hooks must derive the same name.
"""
from __future__ import annotations

from pathlib import Path

_ALLOWED = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_.")


def safe_session_id(session_id: str) -> str:
    if not session_id:
        return ""
    cleaned = "".join(ch if ch in _ALLOWED else "_" for ch in session_id)
    # Collapse anything that could still look like a path element
    return cleaned.replace("..", "_")


def marker_path(session_id: str) -> Path | None:
    safe = safe_session_id(session_id)
    if not safe:
        return None
    path = Path("/tmp") / f"a11y-reviewed-{safe}"
    if path.resolve().parent != Path("/tmp").resolve():
        return None
    return path
