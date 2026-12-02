# dd-interface-review

Owner: Vor Loom. Only Vor Loom uses this skill; other assistants skip it.

Design-review checklist for a screen, page, flow, branch, pull request or uncommitted change. Bundles Jakub Krehel's `interface-review` and `better-*` skills (accessibility, layout, writing, typography, color, UI polish and motion) and applies a binding house note: dd-framework tokens (7px radius mixin, framework colors), Jared's taste rules, and the approved 0.40 dd_airraid HUD plate fade as an accepted exception rather than a HIGH. `afk`, `upskill` and `explain-interface` are not included.

**Documentation only.** No scripts, hooks, `install.sh`, `package.json` or network calls.

## Install — Claude Code plugin

```bash
/plugin marketplace add ldnddev/dd-ai-skills
/plugin install dd-interface-review@dd-skills
```

For other agents, copy `skills/dd-interface-review/` (SKILL.md, SOURCE.md, LICENSE and `references/`) into the skill library. There is no `install.sh`, because nothing needs to run.

## Files

- `skills/dd-interface-review/SKILL.md` — house note and how to run the checklist
- `skills/dd-interface-review/SOURCE.md` — author credit, pinned commit, file list and edits
- `skills/dd-interface-review/LICENSE` — upstream MIT license (Copyright (c) 2026 Jakub Krehel)
- `skills/dd-interface-review/references/` — verbatim markdown from the pinned upstream skills

Upstream: [jakubkrehel/skills](https://github.com/jakubkrehel/skills) at `672ae44ace6aaed65b86cbb1e2fd6fbea0e79578`.
