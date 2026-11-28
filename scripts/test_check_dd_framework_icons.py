"""Regression tests for scripts/check_dd_framework_icons.py (run: python3 -m unittest discover -s scripts)."""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))

import check_dd_framework_icons as chk  # noqa: E402

SKILL = chk.FRAMEWORK / "skills/dd-framework"
VENDOR = chk.VENDOR


class IconCheckTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="dd-icons-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        shutil.copytree(REPO / chk.FRAMEWORK, self.tmp / chk.FRAMEWORK,
                        ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
        for name in chk.ROOT_DOCS:
            if (REPO / name).is_file():
                shutil.copy(REPO / name, self.tmp / name)

    def errors(self) -> list[str]:
        return chk.run_checks(self.tmp)

    def assertFails(self, needle: str) -> None:
        errs = self.errors()
        self.assertTrue(any(needle in e for e in errs), f"expected {needle!r} in {errs}")

    def append(self, rel: Path, text: str) -> None:
        p = self.tmp / rel
        p.write_text(p.read_text(encoding="utf-8") + text, encoding="utf-8")

    # ---- baseline ----
    def test_repository_passes(self) -> None:
        self.assertEqual(chk.run_checks(REPO), [])

    # ---- Font Awesome must not return ----
    def test_fa_class_in_html_fails(self) -> None:
        self.append(SKILL / "assets/components/dd-card.html", '\n<i class="fa-solid fa-caret-right" aria-hidden="true"></i>\n')
        self.assertFails("fa-")

    def test_fa_prefix_class_only_fails(self) -> None:
        self.append(SKILL / "assets/components/dd-card.html", '\n<i class="fas" aria-hidden="true"></i>\n')
        self.assertFails("fa / fas")

    def test_font_awesome_name_in_spec_fails(self) -> None:
        self.append(SKILL / "assets/components/dd-hero.spec.md", "\nUses Font Awesome for icons.\n")
        self.assertFails("Font Awesome reference")

    def test_fa_in_js_classlist_fails(self) -> None:
        self.append(SKILL / "assets/source/js/components/_dd_search.js", "\nel.classList.add('fa');\n")
        self.assertFails("classList")

    def test_fa_scss_variable_and_font_family_fail(self) -> None:
        self.append(SKILL / "assets/source/scss/partials/_mixins.scss", '\n$x: "Font Awesome 6 Pro";\n$fa-css-prefix: fa;\n')
        errs = self.errors()
        self.assertTrue(any("Font Awesome reference" in e for e in errs))

    def test_fontawesome_folder_fails(self) -> None:
        d = self.tmp / SKILL / "assets/source/scss/fontawesome"
        d.mkdir(parents=True)
        (d / "_core.scss").write_text("// empty\n")
        self.assertFails("Font Awesome file or folder")

    def test_fa_webfont_file_fails(self) -> None:
        d = self.tmp / SKILL / "assets/source/webfonts"
        d.mkdir(parents=True)
        (d / "fa-solid-900.woff2").write_bytes(b"\0wOF2")
        self.assertFails("Font Awesome file or folder")

    def test_stray_font_file_fails(self) -> None:
        (self.tmp / SKILL / "assets/source/other.woff2").write_bytes(b"\0wOF2")
        self.assertFails("font file outside")

    def test_fa_in_root_doc_fails(self) -> None:
        self.append(Path("framework-convert.md"), '\nUse `<i class="fa-regular fa-bars">`.\n')
        self.assertFails("framework-convert.md")

    # ---- ri-* classes must exist ----
    def test_unknown_ri_class_fails(self) -> None:
        self.append(SKILL / "assets/components/dd-card.html", '\n<i class="ri-not-a-real-icon-line" aria-hidden="true"></i>\n')
        self.assertFails("ri-not-a-real-icon-line does not exist")

    def test_known_ri_class_passes(self) -> None:
        self.append(SKILL / "assets/components/dd-card.html", '\n<i class="ri-home-line ri-lg" aria-hidden="true"></i>\n')
        self.assertEqual(self.errors(), [])

    # ---- SCSS codepoints ----
    def test_unannotated_codepoint_fails(self) -> None:
        self.append(SKILL / "assets/source/scss/components/_dd_links.scss", '\n.x::before { content: "\\f05a"; }\n')
        self.assertFails("needs a '// ri-name' annotation")

    def test_wrong_codepoint_annotation_fails(self) -> None:
        self.append(SKILL / "assets/source/scss/components/_dd_links.scss", '\n.x::before { content: "\\eb99"; } // ri-menu-line\n')
        self.assertFails("is not the codepoint of ri-menu-line")

    def test_correct_codepoint_annotation_passes(self) -> None:
        self.append(SKILL / "assets/source/scss/components/_dd_links.scss", '\n.x::before { content: "\\eb99"; } // ri-close-line\n')
        self.assertEqual(self.errors(), [])

    # ---- accessibility ----
    def test_icon_without_aria_hidden_fails(self) -> None:
        self.append(SKILL / "assets/components/dd-card.html", '\n<i class="ri-menu-line"></i>\n')
        self.assertFails('icon <i> must carry aria-hidden="true"')

    # ---- vendored copy ----
    def test_missing_vendor_json_fails(self) -> None:
        (self.tmp / VENDOR / "VENDOR.json").unlink()
        self.assertFails("VENDOR.json: missing")

    def test_missing_license_fails(self) -> None:
        (self.tmp / VENDOR / "LICENSE").unlink()
        self.assertFails("LICENSE: missing")

    def test_non_apache_license_fails(self) -> None:
        lic = self.tmp / VENDOR / "LICENSE"
        text = "Remix Icon License v1.0\nVersion 1.0 - January 2026\n"
        lic.write_text(text)
        meta_path = self.tmp / VENDOR / "VENDOR.json"
        meta = json.loads(meta_path.read_text())
        meta["files"]["LICENSE"] = hashlib.sha256(text.encode()).hexdigest()
        meta_path.write_text(json.dumps(meta))
        self.assertFails("must be the Apache License 2.0 text")

    def test_modified_vendor_file_fails(self) -> None:
        css = self.tmp / VENDOR / "remixicon.css"
        css.write_text(css.read_text() + "\n.ri-extra-line:before { content: \"\\ffff\"; }\n")
        self.assertFails("SHA-256 does not match")

    def test_missing_font_file_fails(self) -> None:
        (self.tmp / VENDOR / "remixicon.woff2").unlink()
        self.assertFails("remixicon.woff2: missing")

    def test_version_mismatch_with_css_header_fails(self) -> None:
        meta_path = self.tmp / VENDOR / "VENDOR.json"
        meta = json.loads(meta_path.read_text())
        meta["version"] = "4.9.1"
        meta_path.write_text(json.dumps(meta))
        self.assertFails("header does not say 'Remix Icon v4.9.1'")

    def test_inexact_version_fails(self) -> None:
        meta_path = self.tmp / VENDOR / "VENDOR.json"
        meta = json.loads(meta_path.read_text())
        meta["version"] = "^4.8.0"
        meta_path.write_text(json.dumps(meta))
        self.assertFails("exact x.y.z")


if __name__ == "__main__":
    unittest.main()
