# Source and license

This skill bundles a subset of [Jakub Krehel](https://jakub.kr/)'s agent skills from [https://github.com/jakubkrehel/skills](https://github.com/jakubkrehel/skills).

- **Author:** Jakub Krehel
- **Upstream repository:** https://github.com/jakubkrehel/skills
- **Pinned commit:** `672ae44ace6aaed65b86cbb1e2fd6fbea0e79578` (`672ae44`, "Merge pull request #68 from jakubkrehel/add-better-motion")
- **License:** MIT. The upstream LICENSE text, including the copyright line `Copyright (c) 2026 Jakub Krehel`, is included verbatim in [LICENSE](LICENSE) in this folder.

The ldnddev wrapper in this folder (`SKILL.md`, this `SOURCE.md`) is also MIT, consistent with the dd-ai-skills repository license. The copyright in [LICENSE](LICENSE) is Jakub Krehel's and must be kept with these files.

## Scope included

Markdown files only, from these upstream skill directories:

- `skills/interface-review/`
- `skills/better-interface/`
- `skills/better-accessibility/`
- `skills/better-colors/`
- `skills/better-layout/`
- `skills/better-motion/`
- `skills/better-typography/`
- `skills/better-ui/`
- `skills/better-writing/`

Plus the repository-root `LICENSE`.

## Scope excluded

The following upstream skills are not part of this package and must not be added here without a new decision from Jared:

- `afk`
- `upskill`
- `explain-interface`

Also excluded, because this package is markdown only:

- Every `agents/openai.yaml` file
- Scripts or executables (the included skills had none)
- Other upstream skills not in the include list (`break`, `build-design`, `state-machine`, `variant`)

## Files copied (verbatim)

Each file below is a byte-for-byte copy of the same path under `skills/` at the pinned commit. No wording in these files was changed.

- `references/better-accessibility/SKILL.md`  (from `skills/better-accessibility/SKILL.md`)
- `references/better-accessibility/focus-and-keyboard.md`  (from `skills/better-accessibility/focus-and-keyboard.md`)
- `references/better-accessibility/forms.md`  (from `skills/better-accessibility/forms.md`)
- `references/better-accessibility/hit-areas.md`  (from `skills/better-accessibility/hit-areas.md`)
- `references/better-accessibility/motion-and-zoom.md`  (from `skills/better-accessibility/motion-and-zoom.md`)
- `references/better-accessibility/reporting.md`  (from `skills/better-accessibility/reporting.md`)
- `references/better-accessibility/screen-readers.md`  (from `skills/better-accessibility/screen-readers.md`)
- `references/better-accessibility/semantics-and-aria.md`  (from `skills/better-accessibility/semantics-and-aria.md`)
- `references/better-colors/SKILL.md`  (from `skills/better-colors/SKILL.md`)
- `references/better-colors/color-formats.md`  (from `skills/better-colors/color-formats.md`)
- `references/better-colors/color-usage.md`  (from `skills/better-colors/color-usage.md`)
- `references/better-colors/contrast.md`  (from `skills/better-colors/contrast.md`)
- `references/better-colors/palette-generation.md`  (from `skills/better-colors/palette-generation.md`)
- `references/better-colors/palette-structure.md`  (from `skills/better-colors/palette-structure.md`)
- `references/better-colors/reporting.md`  (from `skills/better-colors/reporting.md`)
- `references/better-colors/token-naming.md`  (from `skills/better-colors/token-naming.md`)
- `references/better-interface/SKILL.md`  (from `skills/better-interface/SKILL.md`)
- `references/better-interface/review-format.md`  (from `skills/better-interface/review-format.md`)
- `references/better-layout/SKILL.md`  (from `skills/better-layout/SKILL.md`)
- `references/better-layout/grouping-and-alignment.md`  (from `skills/better-layout/grouping-and-alignment.md`)
- `references/better-layout/reporting.md`  (from `skills/better-layout/reporting.md`)
- `references/better-layout/spacing-and-adaptivity.md`  (from `skills/better-layout/spacing-and-adaptivity.md`)
- `references/better-motion/SKILL.md`  (from `skills/better-motion/SKILL.md`)
- `references/better-motion/drag.md`  (from `skills/better-motion/drag.md`)
- `references/better-motion/enter-exit.md`  (from `skills/better-motion/enter-exit.md`)
- `references/better-motion/icon-transitions.md`  (from `skills/better-motion/icon-transitions.md`)
- `references/better-motion/layout-animation.md`  (from `skills/better-motion/layout-animation.md`)
- `references/better-motion/performance.md`  (from `skills/better-motion/performance.md`)
- `references/better-motion/reporting.md`  (from `skills/better-motion/reporting.md`)
- `references/better-motion/slow-motion.md`  (from `skills/better-motion/slow-motion.md`)
- `references/better-motion/transitions.md`  (from `skills/better-motion/transitions.md`)
- `references/better-typography/SKILL.md`  (from `skills/better-typography/SKILL.md`)
- `references/better-typography/choosing-fonts.md`  (from `skills/better-typography/choosing-fonts.md`)
- `references/better-typography/css-cheat-sheet.md`  (from `skills/better-typography/css-cheat-sheet.md`)
- `references/better-typography/details-and-accessibility.md`  (from `skills/better-typography/details-and-accessibility.md`)
- `references/better-typography/reporting.md`  (from `skills/better-typography/reporting.md`)
- `references/better-typography/spacing-and-sizing.md`  (from `skills/better-typography/spacing-and-sizing.md`)
- `references/better-typography/variable-fonts-and-opentype.md`  (from `skills/better-typography/variable-fonts-and-opentype.md`)
- `references/better-typography/wrapping-and-punctuation.md`  (from `skills/better-typography/wrapping-and-punctuation.md`)
- `references/better-ui/SKILL.md`  (from `skills/better-ui/SKILL.md`)
- `references/better-ui/icons.md`  (from `skills/better-ui/icons.md`)
- `references/better-ui/reporting.md`  (from `skills/better-ui/reporting.md`)
- `references/better-ui/surfaces.md`  (from `skills/better-ui/surfaces.md`)
- `references/better-writing/SKILL.md`  (from `skills/better-writing/SKILL.md`)
- `references/better-writing/patterns.md`  (from `skills/better-writing/patterns.md`)
- `references/better-writing/reporting.md`  (from `skills/better-writing/reporting.md`)
- `references/interface-review/SKILL.md`  (from `skills/interface-review/SKILL.md`)
- `references/interface-review/removed-signals.md`  (from `skills/interface-review/removed-signals.md`)
- `references/interface-review/scope-resolution.md`  (from `skills/interface-review/scope-resolution.md`)
- `LICENSE`  (from the upstream repository root `LICENSE`)


## Edits

- **Copied upstream markdown:** none. The files listed above are unmodified.
- **New ldnddev files, not from upstream:** `SKILL.md` (Vor Loom frontmatter, the binding house note, and how to run the bundled skills) and this `SOURCE.md`.
- **Plugin wiring, not from upstream:** `custom/dd-interface-review/.claude-plugin/plugin.json` and `custom/dd-interface-review/README.md`, plus the catalog entries in the repository README and `.claude-plugin/marketplace.json`.

The house note in `SKILL.md` is an overlay. It is not a fork of the upstream text. Where an upstream example (for example 12-20px radii in `references/better-ui/surfaces.md`) disagrees with dd-framework tokens or with Jared's rules, the house note wins.
