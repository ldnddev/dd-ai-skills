---
name: dd-app-icon
owner: Vor Loom
description: Only Vor Loom uses this skill; other assistants skip it. Use when a new or existing ldnddev app needs an icon set (Linux desktop, Android launcher and Play Store, web favicon/PWA), or an existing icon must be extended to a new platform, in the approved ldnddev icon system.
license: MIT
metadata:
    author: Vor Loom (ldnddev.com)
    version: 1.0.0
---

# dd-app-icon

Only Vor Loom uses this skill; other assistants skip it.

**When to use:** when a new or existing ldnddev app needs an icon set (Linux desktop, Android launcher and Play Store, web favicon/PWA), or an existing icon must be extended to a new platform, in the approved ldnddev icon system.

Owner: Vor Loom (design). Install, `install.sh`, manifests and build wiring belong to Sten Forge; this skill ends at a handoff package.

## The approved ldnddev icon system (Jared, 2026-11-28)

Reference set: the six desktop icons approved "as they are" for dd_dotstore, dd_ftp, dd_emailforge, dd_siteforge, dd_vault and dd_wcag (team #187 to #192). Never modify those; match them.

- Minimal, clean, elegant. Works on light and dark backgrounds. No heavy rounding, no glass, no gradients, no brutalism.
- Flat square tile with very slight rounding: corner radius 24 on a 512 master (about 4.7%).
- Monochrome tile (light, dark or mid-grey) plus **one muted accent** per app. Accents must stay distinct from every existing app's accent (see the table in the reference set's ICONS.md).
- One glyph that says what the app does, centred, drawn as vector paths. Original artwork only. If an icon library helps for ideas, Remix Icon 4.8.0 (Apache-2.0) only, never 4.9.x and never Font Awesome Pro.
- A small vector **d_d** mark bottom-right on every icon (traced from the ldnddev favicon; reuse the existing vector d_d paths, do not re-trace).
- Edge rule: no single tile colour clears 3:1 against both light and dark backgrounds, so light and dark tiles carry a 1-unit `#808080` hairline border. A mid-grey tile (about `#868686`) needs none.

## Steps

1. **Brief.** Ask (through Astra when Jared is not in this chat) one question at a time: what the app does in one sentence, which platforms it ships on, tile tone (light, dark, mid-grey), and the glyph idea. Offer 2-3 glyph options with a recommendation; don't guess.
2. **Pick the accent.** Choose a muted accent not used by another app. Check accent-on-tile and glyph-on-tile contrast with the dd_wcag method (WCAG 2.x relative luminance). Required: at least 3:1 for the glyph against its tile (non-text UI, 1.4.11). Do not rebuild a contrast checker; use dd_wcag or its formula.
3. **Draw the master SVG** at a 512×512 viewBox: tile, hairline (if needed), glyph, d_d. Flat fills only, no filters, no embedded rasters, no text elements (convert to paths), no external references.
4. **Small-size check.** Render at 16, 24, 32 and 48 px. The glyph must still read at 48 px (desktop) and 32 px (favicon). If it doesn't, simplify the glyph or make a dedicated small-size variant (thicker strokes, fewer details). The d_d may be dropped below 48 px; note it.
5. **Export per platform** (sizes below).
6. **Contact sheets.** Make a preview of every size on a light (`#ffffff`/`#f3f3f3`) and dark (`#1e1e1e`/`#000000`) background, plus the new icon next to the existing ldnddev icons, so consistency is visible.
7. **Show Jared** (via Astra) the master and contact sheet with a recommendation before any handoff. Nothing goes to Sten without Jared's approval.
8. **Handoff to Sten**: the package below plus a short spec of where each file goes. Sten installs and wires it.

## Sizes and formats

### Linux desktop (Freedesktop hicolor)
- `<app>.svg` (scalable) plus PNGs at 48, 256 and 512 px (add 16, 24, 32, 64, 128 if the app shows icons in small UI).
- Repo location: `assets/icons/`. Installed to `~/.local/share/icons/hicolor/<size>x<size>/apps/<app>.png` and `scalable/apps/<app>.svg`.
- `.desktop` files use `Icon=<app>` by name, never a path. Ship PNGs too, because SVG support is optional.

### Android launcher
- **Adaptive icon** (API 26+): separate foreground and background layers on a 108×108 dp canvas. Keep all glyph content inside the central 66 dp safe circle (72 dp visible area; the launcher masks the rest). The background is the flat tile colour; the hairline and corner radius are dropped because the launcher's mask shapes the icon.
- **Monochrome layer** (API 33+ themed icons): glyph only, single colour, same safe zone.
- Deliver the layers as vector (for VectorDrawable conversion) plus PNG fallbacks per density at 108 dp: mdpi 108, hdpi 162, xhdpi 216, xxhdpi 324, xxxhdpi 432 px.
- **Legacy launcher icon** (pre-26): full icon at 48 dp: mdpi 48, hdpi 72, xhdpi 96, xxhdpi 144, xxxhdpi 192 px.
- Round variant only if the app targets launchers that need it.
- For Godot apps, Sten maps these to the export preset's launcher icon fields (`launcher_icons/main_192x192`, `launcher_icons/adaptive_foreground_432x432`, `launcher_icons/adaptive_background_432x432`, and `launcher_icons/adaptive_monochrome_432x432`).

### Google Play listing
- App icon 512×512 PNG, 32-bit, max 1 MB, full square (Play applies its own mask and shadow, so no rounding or shadow baked in).
- Feature graphic 1024×500 PNG or JPEG if asked. Play brand assets use the developer name ldnddev; the d_d dark version is the brand short mark.

### Web (favicon and PWA)
- `favicon.svg` (master or simplified small-size version), `favicon.ico` containing 16, 32 and 48 px.
- `apple-touch-icon.png` 180×180, opaque, no transparency, no rounding baked in.
- PWA manifest icons 192 and 512 px, plus a 512 px `maskable` version with content inside the central 80% circle.

## Source files and package layout

```
<app>-icon/
  <app>.svg                 master, 512 viewBox
  <app>-small.svg           only if a small-size variant was needed
  desktop/png/{48,256,512}/<app>.png
  android/adaptive/{foreground,background,monochrome}.svg
  android/png/<density>/...  adaptive layers and legacy icons
  play/icon-512.png
  web/{favicon.svg,favicon.ico,apple-touch-icon.png,icon-192.png,icon-512.png,icon-512-maskable.png}
  previews/contact-light-dark.png, previews/family.png
  ICON.md                   rationale, accent, contrast table, file list, checksums
```

Only the platforms the app actually ships on are included.

## Tooling (Sten pairs on any script; no code in this skill)

- A small generator script renders the master SVG and layer SVGs to every PNG size and builds the ICO. Candidate tools: Inkscape CLI or `rsvg-convert` for SVG to PNG, ImageMagick for the multi-size ICO and contact sheets. Pick whatever is already installed; don't add dependencies without Sten.
- Render with exact pixel sizes; never downscale a large PNG when the SVG can be rendered directly.
- Record a SHA-256 for every delivered file in ICON.md so Sten can verify the commit byte-for-byte.

## Checks before handoff

- [ ] Glyph against tile at least 3:1 (dd_wcag method); table in ICON.md.
- [ ] Tile edge handled: hairline on light/dark tiles, none on mid-grey.
- [ ] Reads at 48 px (desktop) and 32 px (favicon); small variant made if not.
- [ ] Android adaptive content inside the 66 dp safe circle; maskable web icon inside the 80% circle.
- [ ] Accent distinct from every other ldnddev app icon; family preview shows it fits.
- [ ] Master SVG: paths only, no text, no filters, no rasters, no external links.
- [ ] No Font Awesome Pro; no third-party artwork other than Remix Icon 4.8.0 (Apache-2.0) if used, credited in ICON.md.
- [ ] Every file's exact size matches its spec; SHA-256 values recorded.
- [ ] Jared approved (via Astra) before handoff to Sten.
- [ ] No secrets, tokens or personal data anywhere in the package.
