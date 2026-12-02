---
name: dd-interface-review
owner: Vor Loom
description: Only Vor Loom uses this skill; other assistants skip it. Use as a design-review checklist for a screen, page, flow, branch, pull request or uncommitted change, covering accessibility, layout, writing, typography, color, UI polish and motion, with ldnddev house rules applied first.
license: MIT
metadata:
    author: Vor Loom (ldnddev.com)
    version: 1.0.0
---

# dd-interface-review

Only Vor Loom uses this skill; other assistants skip it.

A markdown-only design-review checklist. It bundles Jakub Krehel's `interface-review` and `better-*` skills, then applies a binding house note so reviews follow ldnddev tokens and taste instead of the upstream examples. It reviews and reports only. It does not install dependencies, fetch the network, generate a new look, or change source files.

**Documentation only.** No scripts, hooks, `install.sh`, `package.json` or network calls.

## House note (binding)

Read this section first. It overrides examples, default values and severity calls in the bundled upstream skills whenever they disagree. A finding that follows this note is correct even if an upstream example would have said otherwise.

### (a) Tokens: load `dd-framework`

For web and framework UI, load the `dd-framework` skill and treat it as the token source. Do not invent a palette or radius scale, and do not copy the upstream examples.

- **Colors:** use the Sass color variables in the dd-framework skill, at `assets/source/scss/partials/_variables.scss` (for example `$c_primary_default` and the text and support tokens). Cite that file, not a guessed hex.
- **Radius:** there is no named radius token. The shared `border_radius` mixin in `assets/source/scss/partials/_mixins.scss` defaults to **7px**. Components may already use a few other values from that system (3px, 4px, 6px, 10px on some parts, 50% for dots, 999px for pills). That is already the house default.
- **Never suggest the upstream 12-20px radii.** Jared dislikes heavy rounded corners. A value that already matches the mixin or the component's existing radius is not a finding.

### (b) Jared's taste and product rules

- No heavy rounding.
- Do not invent taste findings. Evidence over opinion. Label unbacked findings as hypotheses.
- Do not duplicate features across apps. Point to the app that already owns the job (for example dd_wcag for contrast checks) instead of rebuilding it.
- Remix Icon 4.8.0 only, never 4.9.x, and no Font Awesome Pro.
- Contrast uses the WCAG 2.x relative-luminance method as dd_wcag does: **4.5:1 for text** and **3:1 for non-text** (1.4.11). Color cannot be the only cue (1.4.1). If an upstream file mentions APCA, treat it as optional extra, never as the pass/fail line.

### (c) dd_airraid HUD exceptions

Framework tokens and the web radius examples do not apply to the dd_airraid pixel HUD.

- Pixel-HUD rules override the web examples: square corners (0 radius) and 1 lp black outlines. Do not propose 12-20px radii or shadow rings in place of that outline.
- The approved **0.40 alpha** score/health plate fade (team #218) is an accepted exception. Note it when it appears. Do not rate it HIGH, and do not block a change on it unless Jared reopens the tradeoff. The fade exists so the plane stays visible under the plate.

## When to use

- Use the bundled `interface-review` rules (`references/interface-review/`) on a branch, pull request or uncommitted change.
- Use the bundled `better-interface` rules (`references/better-interface/`) on a screen, page or flow. That skill routes to the other `better-*` domain files.
- This is a review checklist, not a generator. Do not let `better-ui` or `better-typography` invent a new look.
- Do not load or follow `afk`, `upskill` or `explain-interface`. Those skills are excluded from this package on purpose.

## How to run

1. Read this house note first. It stays in force for the whole review.
2. For web or framework UI, load the `dd-framework` skill and cite its token files as above. For the dd_airraid HUD, use the HUD palette and the rules in (c) instead.
3. Open the matching bundled skill under `references/` and follow it, including its reference markdown in the same folder. When an upstream file says to load `better-accessibility` or another `better-*` skill, read `references/<skill-name>/SKILL.md` in this folder (and its sibling `.md` files). There are no separately installed skills by those upstream names.
4. Verify what you can verify. Measure contrast with the dd_wcag method, or point to dd_wcag; do not rebuild a contrast checker. A check you cannot run is **Not verified**, never a finding.
5. Report in the upstream format (scope, coverage, severity, introduced vs pre-existing), then apply this house note to severity and to any example-driven suggestions before you ship the verdict.

## Bundled upstream skills

All paths are relative to this skill directory. Files are verbatim from [jakubkrehel/skills](https://github.com/jakubkrehel/skills) at commit `672ae44ace6aaed65b86cbb1e2fd6fbea0e79578`.

| Upstream skill | Path | Use |
|---|---|---|
| `interface-review` | `references/interface-review/` | Change-scoped review of a branch, PR or uncommitted diff |
| `better-interface` | `references/better-interface/` | Screen, page or flow review; consolidates the domain skills |
| `better-accessibility` | `references/better-accessibility/` | Keyboard, focus, names, forms, ARIA, motion and zoom |
| `better-layout` | `references/better-layout/` | Grouping, alignment, reading order, adaptivity |
| `better-writing` | `references/better-writing/` | Labels, errors, empty states, confirmations |
| `better-typography` | `references/better-typography/` | Type scale, spacing, wrapping, punctuation |
| `better-colors` | `references/better-colors/` | Tokens, usage, contrast measurement |
| `better-ui` | `references/better-ui/` | Surfaces, icons, polish (apply the radius rules in the house note) |
| `better-motion` | `references/better-motion/` | Duration, easing, enters, exits, layout animation |

Source, pin, file list, edits and the upstream MIT license are in [SOURCE.md](SOURCE.md) and [LICENSE](LICENSE).
