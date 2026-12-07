#!/usr/bin/env python3
"""House-style check for roundup text files. Local only, no network.

Example:
  style_check.py roundup.md roundup.html

Errors (exit code 1):
  - em dash (U+2014) or en dash (U+2013) anywhere in the file
Warnings (reported, exit code 0):
  - other non-ASCII punctuation: curly quotes, ellipsis, minus sign, non-breaking
    space, and similar. Replace them with plain ASCII where it is easy.
"""

from __future__ import annotations

import argparse
import sys
import unicodedata
from pathlib import Path

ERROR_CHARS = {"\u2014": "em dash", "\u2013": "en dash"}


def scan(text: str) -> tuple[list, list]:
    errors, warnings = [], []
    for n, line in enumerate(text.splitlines(), 1):
        for ch in line:
            if ch in ERROR_CHARS:
                errors.append((n, f"{ERROR_CHARS[ch]} (U+{ord(ch):04X})"))
            elif ord(ch) > 127 and unicodedata.category(ch).startswith(("P", "Z", "S")):
                warnings.append((n, f"{unicodedata.name(ch, 'non-ASCII')} (U+{ord(ch):04X})"))
    return errors, warnings


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("files", nargs="+")
    args = p.parse_args(argv)
    failed = False
    for f in args.files:
        errors, warnings = scan(Path(f).read_text(encoding="utf-8", errors="replace"))
        for n, what in errors:
            print(f"ERROR {f}:{n}: {what}")
        for n, what in warnings:
            print(f"WARN  {f}:{n}: {what}")
        failed = failed or bool(errors)
        print(f"{f}: {len(errors)} errors, {len(warnings)} warnings")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
