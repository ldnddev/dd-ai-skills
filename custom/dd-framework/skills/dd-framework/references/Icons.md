# Icons — Remix Icon

dd-framework uses [Remix Icon](https://remixicon.com) as its only icon font. Font Awesome is not used and must not be reintroduced (the Pro license is commercial and this repo is public).

## Pinned version and license

| Item | Value |
|---|---|
| Version | **4.8.0** (pinned exactly, see `assets/source/vendors/remixicon/VENDOR.json`) |
| License | Apache License 2.0 (`assets/source/vendors/remixicon/LICENSE`) |
| Source | npm tarball `remixicon@4.8.0` (integrity hash recorded in `VENDOR.json`) |
| Shipped files | `remixicon.css`, `remixicon.woff2`, `remixicon.woff` (unmodified upstream files, SHA-256 in `VENDOR.json`) |
| Not shipped | `remixicon.eot`, `remixicon.svg`, `remixicon.ttf` (legacy formats, not needed by supported browsers) |

**Do not bump to 4.9.0 or later without Jared's approval.** From 4.9.0 (January 2026) upstream replaced Apache-2.0 with the custom "Remix Icon License v1.0" (restrictions on standalone icon sales, competing icon libraries and logo use). The npm `license` field still says `Apache-2.0` for those releases, so check the `License` file in the tarball, not the metadata. `scripts/check_dd_framework_icons.py` fails if the vendored LICENSE is not Apache 2.0.

Remix Design asks that the icons not be sold as a standalone product. dd-framework only uses them as UI elements, which is fine.

## Loading

The icon font is **not compiled into `style.css`**. In a consumer project, copy `assets/source/vendors/remixicon/` (`remixicon.css`, `remixicon.woff2`, `remixicon.woff`) next to the built CSS (for example `web/assets/vendor/remixicon/`) and load it once, globally:

```html
<link rel="stylesheet" href="/assets/vendor/remixicon/remixicon.css">
```

Self-host it. Do not load Remix Icon from a CDN, so the version stays pinned and no third party sees page loads. If a CDN is ever unavoidable, pin the exact version and add `integrity` and `crossorigin="anonymous"`.

## Markup

```html
<!-- Decorative icon (the default) -->
<i class="ri-menu-line" aria-hidden="true"></i>

<!-- Icon-only control: the name comes from visually-hidden text -->
<button type="button"><i class="ri-close-line" aria-hidden="true"></i><span class="visually-hidden">Close menu</span></button>
```

Rules:

- Class names are `ri-<name>-line` (outline, replaces Font Awesome regular) or `ri-<name>-fill` (solid, replaces Font Awesome solid). Brand icons use the same pattern (for example `ri-facebook-circle-fill`).
- One class per icon. There is no style prefix class (the old `fa-solid` / `fa-regular` / `fa-brands` prefixes are gone).
- The glyph is always a separate `<i>` child with `aria-hidden="true"`. Never put `ri-*` on a `<button>` or `<a>` itself: the glyph is injected as `::before` content and some screen readers append it to the accessible name.
- Never let an icon be the only carrier of meaning (1.4.1, 1.1.1). Pair it with text, a `visually-hidden` label, or an `aria-label` on the control.
- Sizing helpers from the Remix stylesheet: `ri-xs`, `ri-sm`, `ri-lg`, `ri-xl`, `ri-1x` to `ri-10x`, `ri-fw`.
- In SCSS pseudo-elements use `@include mixins.font_icon();` plus the codepoint, and annotate the codepoint with its name: `content: "\eb99"; // ri-close-line`. The check script verifies each annotation against the vendored CSS.
- To find a name or codepoint, search `assets/source/vendors/remixicon/remixicon.css` for `.ri-<name>:before`.

## Icons used by the framework

Every `ri-*` class used anywhere in dd-framework must appear in the vendored CSS (checked automatically).

| Where | Old Font Awesome | Remix Icon |
|---|---|---|
| `dd-blockquote` default quote glyph | `fa-regular fa-message-quote` | `ri-chat-quote-line` |
| `dd-card` link arrow | `fa-solid fa-caret-right` | `ri-arrow-right-s-fill` |
| `dd-footer` Facebook | `fa-brands fa-facebook` | `ri-facebook-circle-fill` |
| `dd-footer` Instagram | `fa-brands fa-instagram` | `ri-instagram-line` |
| `dd-header` close button | `fa-regular fa-times` | `ri-close-line` |
| `dd-header` menu button | `fa-regular fa-bars` | `ri-menu-line` |
| Search toggle (JS) | `fa-magnifying-glass` | `ri-search-line` |
| `dd-links` play | `fa-play` | `ri-play-fill` |
| `dd-alert` info (`\f05a`) | `circle-info` | `ri-information-fill` (`\ee58`) |
| `dd-alert` warning (`\f071`) | `triangle-exclamation` | `ri-alert-fill` (`\ea20`) |
| `dd-alert` error (`\e417`) | `hexagon-exclamation` | `ri-spam-2-fill` (`\f168`, octagon, closest shape) |
| `dd-alert` success (`\f058`) | `circle-check` | `ri-checkbox-circle-fill` (`\eb80`) |
| Submenu closed (`\f0d7`) | `caret-down` | `ri-arrow-down-s-fill` (`\ea4d`) |
| Submenu open (`\f0d8`) | `caret-up` | `ri-arrow-up-s-fill` (`\ea77`) |
| `a[href^=mailto]` (`\f2b6`) | `envelope-open` | `ri-mail-open-fill` (`\eef9`) |
| `a[href^=tel]` (`\f095`) | `phone` | `ri-phone-fill` (`\efe9`) |
| `a[href$=".pdf"]` (`\f1c1`) | `file-pdf` | `ri-file-pdf-fill` (`\ecfc`) |
| `a[target=_blank]` (`\f360`) | `square-up-right` | `ri-share-box-fill` (`\f0f3`) |

## Upgrading Remix Icon

1. Read the `License` file inside the new npm tarball. If it is not Apache 2.0, stop and ask Jared.
2. Replace the three files and `LICENSE`, then update `VENDOR.json` (version, `npm_integrity`, SHA-256 of each file).
3. Run `python3 scripts/check_dd_framework_icons.py`. Codepoints can change between releases, so fix any annotation it reports.
