#!/usr/bin/env python3
"""
Regression checks for the dd-framework icon system (Remix Icon).

Fails (exit 1) if:
- any Font Awesome file, folder or webfont reappears in custom/dd-framework
- any Font Awesome reference reappears ("Font Awesome", fontawesome, fa-* classes,
  fas/far/fal/fab/fat/fad classes, .fa selectors, $fa- / --fa- variables) in
  custom/dd-framework or the root docs (README.md, components.md, design.md,
  framework-convert.md). references/Icons.md and the helper CLI + its tests may
  name Font Awesome, because they document and detect the removed classes
- any ri-* class used in dd-framework does not exist in the vendored remixicon.css
- any private-use `content: "\\eXXX"` codepoint in dd-framework SCSS is missing its
  `// ri-name` annotation, names an unknown icon, or does not match that icon's codepoint
- any <i class=...> icon element in the component HTML or specs lacks aria-hidden="true"
- the vendored Remix Icon copy is incomplete: VENDOR.json, LICENSE (must be Apache 2.0),
  the css header version, or the SHA-256 of a vendored file does not match

Usage: python3 scripts/check_dd_framework_icons.py [--root PATH]
Prints one line per finding: [ERROR] <path>:<line>: <message>
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

FRAMEWORK = Path("custom/dd-framework")
VENDOR = FRAMEWORK / "skills/dd-framework/assets/source/vendors/remixicon"
SCSS_DIR = FRAMEWORK / "skills/dd-framework/assets/source/scss"
ROOT_DOCS = ["README.md", "components.md", "design.md", "framework-convert.md"]

# Files that document or detect the removed classes, so they may name Font Awesome.
MENTION_ALLOWED = {
    FRAMEWORK / "skills/dd-framework/references/Icons.md",
    FRAMEWORK / "skills/dd-framework/scripts/dd_framework_helper.py",
    FRAMEWORK / "skills/dd-framework/scripts/test_dd_framework_helper.py",
}

REQUIRED_VENDOR_FILES = ["LICENSE", "remixicon.css", "remixicon.woff2", "remixicon.woff"]
FONT_EXTS = {".woff", ".woff2", ".ttf", ".otf", ".eot"}

FA_PATTERNS = [
    (re.compile(r"font[\s_-]*awesome|fontawesome|fortawesome", re.I), "Font Awesome reference"),
    (re.compile(r"(?<![A-Za-z0-9_-])fa-[a-z0-9]"), "fa-* class or name"),
    (re.compile(r"--fa-[a-z0-9]"), "--fa-* custom property"),
    (re.compile(r"\$fa-[a-z0-9]"), "$fa-* SCSS variable"),
    (re.compile(r"(?<![\w-])\.fa[srlbdt]?(?![\w-])"), ".fa / .fas / .far / ... selector"),
    (re.compile(r"""\bclass(?:Name)?\s*=\s*["'][^"']*(?<![\w-])fa[srlbdt]?(?![\w-])"""), "fa / fas / far / ... class"),
    (re.compile(r"""classList\.\w+\(\s*["']fa[srlbdt]?["']"""), "fa / fas / far / ... classList use"),
    (re.compile(r"webfonts/"), "webfonts/ path (Font Awesome layout)"),
]

RI_TOKEN = re.compile(r"(?<![A-Za-z0-9_-])ri-[a-z0-9]+(?:-[a-z0-9]+)*")
CSS_RI_SELECTOR = re.compile(r"\.(ri-[a-z0-9]+(?:-[a-z0-9]+)*)\b")
CSS_RI_CODEPOINT = re.compile(r'\.(ri-[a-z0-9]+(?:-[a-z0-9]+)*):before\s*\{\s*content:\s*"\\([0-9a-fA-F]+)"')
SCSS_CONTENT = re.compile(r"""content:\s*["']\\([0-9a-fA-F]{3,6})["']\s*;?(.*)$""")
ANNOTATION = re.compile(r"//\s*(ri-[a-z0-9]+(?:-[a-z0-9]+)*)\b")
I_TAG = re.compile(r"<i\b[^>]*\bclass\s*=[^>]*>", re.I)


def _is_text(path: Path) -> bool:
    try:
        return b"\0" not in path.read_bytes()[:4096]
    except OSError:
        return False


def _files(root: Path) -> list[Path]:
    """Every file under custom/dd-framework (minus the vendored copy) plus the root docs."""
    out: list[Path] = []
    for p in sorted((root / FRAMEWORK).rglob("*")):
        if p.is_file() and not _under(p, root / VENDOR) and not _skipped(p):
            out.append(p)
    for name in ROOT_DOCS:
        p = root / name
        if p.is_file():
            out.append(p)
    return out


SKIP_DIRS = {"__pycache__", ".pytest_cache", "node_modules"}


def _skipped(path: Path) -> bool:
    """Tool caches are not part of the skill."""
    return any(part in SKIP_DIRS for part in path.parts)


def _under(path: Path, folder: Path) -> bool:
    try:
        path.relative_to(folder)
        return True
    except ValueError:
        return False


def check_fa_files(root: Path, errors: list[str]) -> None:
    """No Font Awesome folders, files or webfonts anywhere in the skill."""
    for p in sorted((root / FRAMEWORK).rglob("*")):
        if _under(p, root / VENDOR) or _skipped(p):
            continue
        rel = p.relative_to(root)
        low = "/".join(part.lower() for part in rel.parts)
        if re.search(r"font[-_]?awesome|fortawesome", low) or re.search(r"(^|/)fa-[a-z0-9-]+(\.|/|$)", low):
            errors.append(f"[ERROR] {rel}: Font Awesome file or folder must not exist")
        elif p.is_file() and p.suffix.lower() in FONT_EXTS:
            errors.append(f"[ERROR] {rel}: font file outside the vendored Remix Icon folder")
    if (root / FRAMEWORK / "skills/dd-framework/assets/source/webfonts").exists():
        errors.append(f"[ERROR] {FRAMEWORK}: webfonts/ folder must not exist")


def check_fa_references(root: Path, errors: list[str]) -> None:
    for p in _files(root):
        rel = p.relative_to(root)
        if rel in MENTION_ALLOWED or not _is_text(p):
            continue
        for n, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            for rx, what in FA_PATTERNS:
                if rx.search(line):
                    errors.append(f"[ERROR] {rel}:{n}: {what} (icons are Remix Icon ri-* classes)")
                    break


def load_vendor_css(root: Path, errors: list[str]) -> tuple[set[str], dict[str, str]]:
    css_path = root / VENDOR / "remixicon.css"
    if not css_path.is_file():
        return set(), {}
    css = css_path.read_text(encoding="utf-8")
    classes = set(CSS_RI_SELECTOR.findall(css))
    codes = {name: code.lower() for name, code in CSS_RI_CODEPOINT.findall(css)}
    if not codes:
        errors.append(f"[ERROR] {css_path.relative_to(root)}: no ri-* glyph rules found")
    return classes, codes


def check_ri_classes(root: Path, known: set[str], errors: list[str]) -> None:
    if not known:
        return
    for p in _files(root):
        if not _is_text(p):
            continue
        rel = p.relative_to(root)
        for n, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            for m in RI_TOKEN.finditer(line):
                if line[m.end():m.end() + 1] == "-":  # a wildcard such as "ri-foo-*", not a class name
                    continue
                if m.group(0) not in known:
                    errors.append(f"[ERROR] {rel}:{n}: {m.group(0)} does not exist in vendored remixicon.css")


def check_scss_codepoints(root: Path, codes: dict[str, str], errors: list[str]) -> None:
    for p in sorted((root / SCSS_DIR).rglob("*.scss")):
        rel = p.relative_to(root)
        for n, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            m = SCSS_CONTENT.search(line)
            if not m:
                continue
            cp = int(m.group(1), 16)
            if not (0xE000 <= cp <= 0xF8FF):  # ordinary characters such as arrows are fine
                continue
            note = ANNOTATION.search(m.group(2))
            if not note:
                errors.append(f"[ERROR] {rel}:{n}: icon codepoint \\{m.group(1)} needs a '// ri-name' annotation")
            elif note.group(1) not in codes:
                errors.append(f"[ERROR] {rel}:{n}: {note.group(1)} does not exist in vendored remixicon.css")
            elif codes[note.group(1)] != m.group(1).lower().lstrip("0"):
                errors.append(
                    f"[ERROR] {rel}:{n}: \\{m.group(1)} is not the codepoint of {note.group(1)} "
                    f"(expected \\{codes[note.group(1)]})")


def check_icon_aria(root: Path, errors: list[str]) -> None:
    folder = root / FRAMEWORK / "skills/dd-framework/assets/components"
    for p in sorted(folder.glob("*")):
        if p.suffix not in {".html", ".md"}:
            continue
        rel = p.relative_to(root)
        for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            for tag in I_TAG.findall(line):
                if 'aria-hidden="true"' not in tag and 'role="img"' not in tag:
                    errors.append(f'[ERROR] {rel}:{n}: icon <i> must carry aria-hidden="true"')


def check_vendor(root: Path, errors: list[str]) -> None:
    folder = root / VENDOR
    rel = VENDOR
    meta_path = folder / "VENDOR.json"
    if not meta_path.is_file():
        errors.append(f"[ERROR] {rel}/VENDOR.json: missing (pinned version record)")
        return
    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        errors.append(f"[ERROR] {rel}/VENDOR.json: invalid JSON: {e}")
        return
    version = str(meta.get("version", ""))
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        errors.append(f"[ERROR] {rel}/VENDOR.json: version must be an exact x.y.z, got {version!r}")
    if meta.get("name") != "remixicon":
        errors.append(f"[ERROR] {rel}/VENDOR.json: name must be 'remixicon'")
    if meta.get("license") != "Apache-2.0":
        errors.append(f"[ERROR] {rel}/VENDOR.json: license must be 'Apache-2.0' (4.9.0+ uses a custom license, see references/Icons.md)")
    if not str(meta.get("npm_integrity", "")).startswith("sha512-"):
        errors.append(f"[ERROR] {rel}/VENDOR.json: npm_integrity (sha512-...) is required")

    files = meta.get("files", {})
    for name in REQUIRED_VENDOR_FILES:
        if name not in files:
            errors.append(f"[ERROR] {rel}/VENDOR.json: files.{name} hash missing")
        if not (folder / name).is_file():
            errors.append(f"[ERROR] {rel}/{name}: missing")
    for name, want in files.items():
        path = folder / name
        if path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() != want:
            errors.append(f"[ERROR] {rel}/{name}: SHA-256 does not match VENDOR.json (vendored file was modified)")

    lic = folder / "LICENSE"
    if lic.is_file():
        text = lic.read_text(encoding="utf-8", errors="replace")
        if "Apache License" not in text or "Version 2.0" not in text or "Remix Icon License" in text:
            errors.append(f"[ERROR] {rel}/LICENSE: must be the Apache License 2.0 text")
    css = folder / "remixicon.css"
    if css.is_file():
        head = "\n".join(css.read_text(encoding="utf-8").splitlines()[:12])
        if f"Remix Icon v{version}" not in head:
            errors.append(f"[ERROR] {rel}/remixicon.css: header does not say 'Remix Icon v{version}'")
        if "Apache License Version 2.0" not in head:
            errors.append(f"[ERROR] {rel}/remixicon.css: header does not say Apache License Version 2.0")


def run_checks(root: Path) -> list[str]:
    errors: list[str] = []
    check_fa_files(root, errors)
    check_fa_references(root, errors)
    check_vendor(root, errors)
    classes, codes = load_vendor_css(root, errors)
    check_ri_classes(root, classes, errors)
    check_scss_codepoints(root, codes, errors)
    check_icon_aria(root, errors)
    return errors


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent,
                    help="repository root (default: this repo)")
    args = ap.parse_args(argv)
    errors = run_checks(args.root.resolve())
    for line in errors:
        print(line)
    if errors:
        print(f"{len(errors)} icon check failure(s)")
        return 1
    print("dd-framework icon checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
