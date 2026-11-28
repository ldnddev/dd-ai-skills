#!/usr/bin/env bash
# Accessibility Agents - PreToolUse enforcement hook
# BLOCKS Edit/Write to UI files until accessibility-lead is consulted.
# Uses permissionDecision: "deny" to reject the tool call.
set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec python3 "$DIR/a11y-enforce-edit.py"
