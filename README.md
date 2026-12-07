# dd-skills

Custom Claude Code plugin marketplace by [ldnddev](https://ldnddev.com). Single git repo, multiple installable plugins, each independently versioned and selectable.

## What's in here

| Plugin | Skill name | Purpose | Deps | Owner |
|---|---|---|---|---|
| [dd-crawl](custom/dd-crawl-audit/) | `dd-crawl` | Whole-site URL map and HTTP fate (404s, redirects, chrome) | — | Leif Oracle |
| [dd-designmd](custom/dd-designmd/) | `dd-designmd` | Semantic design system from URL → `{domain}-design.md` + tokens | — | Vor Loom |
| [dd-a11y](custom/dd-a11y-audit/) | `dd-a11y` | WCAG 2.2 accessibility audit (Playwright + axe-core), single + multi-page | npm | Vor Loom |
| [dd-blogs](custom/dd-blogs/) | `dd-blogs` | ldnddev brand-tone blog copywriting + deliverables | — | Freyja Quill (pending a dd_siteforge rewrite) |
| [dd-framework](custom/dd-framework/) | `dd-framework` | ldnddev Framework component authoring (`dd-hero`, `dd-card`, etc.) | — | Sten Forge |
| [dd-seo](custom/dd-seo-audit/) | `dd-seo` | SEO audits: on-page, technical, content, schema, GEO/AEO (not a speed or crawl product) | python | Leif Oracle |
| [dd-vreg](custom/dd-vreg-audit/) | `dd-vreg` | Two-site screenshot diff reporter (Playwright + pixelmatch) | npm | Vor Loom |
| [dd-site-compare](custom/dd-site-compare-audit/) | `dd-site-compare` | Multi-site homepage competitive comparison (positioning, conversion, cheap tech/size columns) | — | Leif Oracle |
| [dd-site-speed](custom/dd-site-speed-audit/) | `dd-site-speed` | Page speed / Core Web Vitals depth (PSI lab + field) + dashboard + task list | — | Leif Oracle |
| [dd-audit](custom/dd-audit/) | `dd-audit` | Orchestrator: nested crawl + SEO + speed dashboards under one cover page (requires those plugins + dd-site-compare) | — | Leif Oracle |
| [dd-log-analyzer](custom/dd-log-analyzer/) | `dd-log-analyzer` | Access-log dashboard: visitors, browsers vs crawlers, status, URLs, referrers, TLS, optional country/network | — | Leif Oracle |
| [dd-godot-device-gate](custom/dd-godot-device-gate/) | `dd-godot-device-gate` | dd_airraid (Godot 4.7) perf and device gate runbook: live PC frame A/B and phone check. Docs only | — | Sten Forge |
| [dd-team-onboarding](custom/dd-team-onboarding/) | `dd-team-onboarding` | Checklist for adding a new AI teammate: role doc, intros, roster and routing, weekly review. Docs only | — | Astra Atlas |
| [dd-research-brief](custom/dd-research-brief/) | `dd-research-brief` | Research reports and fact-checks with sourced claims and confidence levels. Docs only | — | Runa Lens |
| [dd-voice-check](custom/dd-voice-check/) | `dd-voice-check` | Review outgoing copy against ldnddev voice and content rules. Docs only | — | Freyja Quill |
| [dd-growth-report](custom/dd-growth-report/) | `dd-growth-report` | Monthly growth report (Search Console, GA4, GBP, Ubersuggest) with a read-only pull script | python | Leif Oracle |
| [dd-app-icon](custom/dd-app-icon/) | `dd-app-icon` | Approved ldnddev app-icon system and handoff package. Design only | — | Vor Loom |
| [dd-interface-review](custom/dd-interface-review/) | `dd-interface-review` | Design-review checklist (Jakub Krehel's interface-review and better-* skills) with a house note for dd-framework tokens and HUD exceptions. Docs only | — | Vor Loom |
| [dd-security-roundup](custom/dd-security-roundup/) | `dd-security-roundup` | Weekly security roundup for PHP, Pantheon, WordPress and Drupal with sources, triage, link check and optional read-only scripts | python | Runa Lens |
| [dd-capture-review](custom/dd-capture-review/) | `dd-capture-review` | Frame-accurate review of device captures: native lp ffmpeg frames, A/B alignment, dd_wcag contrast sampling, linkable capture checklist. Docs only | — | Vor Loom |
| [dd-promo-cut](custom/dd-promo-cut/) | `dd-promo-cut` | Captioned promo and explainer videos: piper VO, Whisper word timings, Remotion template with FFmpeg fallback, claims-on-screen review | python, npm (template only) | Sif Reel |

## Install

Add this marketplace once, then install plugins independently.

```bash
/plugin marketplace add ldnddev/dd-ai-skills
/plugin install dd-a11y@dd-skills
/plugin install dd-seo@dd-skills
/plugin install dd-vreg@dd-skills
# ...etc
```

Update later:

```bash
/plugin marketplace update dd-skills
/plugin update dd-a11y@dd-skills
```

Remove:

```bash
/plugin uninstall dd-a11y@dd-skills
```

## Codex install (legacy)

Each plugin ships its own `install.sh` for Codex CLI. Run from the plugin's directory:

```bash
bash custom/dd-a11y-audit/install.sh    # → ~/.codex/skills/dd-a11y/
bash custom/dd-blogs/install.sh         # → ~/.codex/skills/dd-blogs/
bash custom/dd-framework/install.sh     # → ~/.codex/skills/dd-framework/
bash custom/dd-seo-audit/install.sh          # → ~/.codex/skills/dd-seo/
bash custom/dd-vreg-audit/install.sh         # → ~/.codex/skills/dd-vreg/
bash custom/dd-site-compare-audit/install.sh # → ~/.codex/skills/dd-site-compare/
bash custom/dd-site-speed-audit/install.sh   # → ~/.codex/skills/dd-site-speed/
bash custom/dd-audit/install.sh              # → ~/.codex/skills/dd-audit/
bash custom/dd-log-analyzer/install.sh       # → ~/.codex/skills/dd-log-analyzer/
```

Override install root with `CODEX_HOME=/path` env var.

## Repo layout

```
dd-ai-skills/
├── .claude-plugin/marketplace.json   ← lists every plugin in this repo
├── LICENSE
├── README.md                          ← you are here
├── contrib/                           ← (placeholder, third-party contributions)
└── custom/
    ├── dd-a11y-audit/                 ← plugin root
    │   ├── .claude-plugin/plugin.json
    │   ├── skills/dd-a11y/SKILL.md    ← canonical skill body
    │   ├── hooks/{hooks.json, *.sh}
    │   ├── scripts/, templates/, package.json
    │   ├── install.sh                 ← Codex install path
    │   └── README.md
    ├── dd-blogs/                      ← (same pattern)
    ├── dd-framework/
    ├── dd-seo-audit/
    ├── dd-vreg-audit/
    ├── dd-site-compare-audit/
    └── dd-log-analyzer/
```

## How a plugin is wired

Each `custom/<plugin>/` is self-contained:

- `.claude-plugin/plugin.json` — declares `name`, `skills`, optional `hooks`
- `skills/<skill-name>/SKILL.md` — canonical skill body. Frontmatter `name:` is the trigger identifier
- `hooks/hooks.json` (optional) — uses `${CLAUDE_PLUGIN_ROOT}` for portable paths
- `package.json` (optional) — npm deps; `postinstall` may pull browsers
- `install.sh` — Codex install path; promotes `skills/<name>/SKILL.md` to install root and renders `settings.json` from `hooks/hooks.json`

`${CLAUDE_PLUGIN_ROOT}` resolves per-plugin, so plugins do not collide. `node_modules`, sentinels (`.dd-*-bootstrap.ok`), and hook state are isolated.

## First-session bootstrap

`dd-a11y` and `dd-vreg` use a `SessionStart` hook (`hooks/bootstrap.sh`) that runs `npm ci` (or `npm install`) on first session — and Playwright Chromium download. Idempotent. Subsequent sessions short-circuit on a sentinel file.

Skip browser download:

```bash
DD_A11Y_SKIP_BROWSER=1   # for dd-a11y
DD_VREG_SKIP_BROWSER=1   # for dd-vreg
```

## Adding a new plugin to this marketplace

1. `mkdir -p custom/<new-plugin>/{.claude-plugin,skills/<skill-name>}`
2. Write `custom/<new-plugin>/.claude-plugin/plugin.json`:
   ```json
   {
     "name": "dd-<short>",
     "version": "1.0.0",
     "description": "...",
     "skills": ["./skills/<skill-name>"]
   }
   ```
3. Write `custom/<new-plugin>/skills/<skill-name>/SKILL.md` with frontmatter `name: <skill-name>` + description.
4. (Optional) Add `hooks/hooks.json`, `package.json`, `install.sh`.
5. Append entry to root `.claude-plugin/marketplace.json` `plugins[]`.
6. Commit + push. Users run `/plugin marketplace update dd-skills` to see it.

## CI / local validation

GitHub Actions runs on every push + PR via `.github/workflows/validate.yml`. It validates:

- Marketplace + plugin manifests (`scripts/validate_marketplace.py` — stdlib only, no install needed)
- Shell script syntax (`shellcheck --severity=error` over every `install.sh` and `hooks/*.sh`)
- JSON files parse (`jq`)
- npm lockfiles consistent with package.json (`npm ci --ignore-scripts` per plugin)

Run locally before committing:

```bash
python3 scripts/validate_marketplace.py
```

The validator enforces:

- Plugin name matches `dd-<short>` regex
- Plugin name in marketplace == name in plugin.json == skill `name:` in SKILL.md frontmatter
- Each declared skill path resolves to a directory with a SKILL.md
- Hook commands use `${CLAUDE_PLUGIN_ROOT}` for portability (warn if not)
- npm dependencies pinned to exact versions (warn on `^`/`~`)
- package.json name == plugin name; package-lock.json name == package.json name
- License is `MIT` across `plugin.json` (required), `package.json` (required if file exists), and `SKILL.md` frontmatter (required if `license:` declared)
- bash syntax of install.sh + hook scripts

## Conventions

- Plugin name: `dd-<short>` (e.g. `dd-a11y`, `dd-seo`)
- Skill name (inside `SKILL.md`): matches the plugin name. All skills use the `dd-` prefix.
- Codex install dir = skill name (matches Codex's `~/.codex/skills/<skill-name>` lookup)
- One canonical `SKILL.md` per skill, lives at `skills/<skill-name>/SKILL.md`. `install.sh` copies it to install root for Codex.
- Pin npm deps to exact versions (no `^`/`~`). Pinning `playwright` pins Chromium revision transitively.
- Hook scripts use `${CLAUDE_PLUGIN_ROOT}` (Claude Code) or fall back to `$(dirname $0)/..` (Codex).

## License

[MIT](LICENSE)

## Author

Jared Lyvers · [ldnddev.com](https://ldnddev.com) · jared@ldnddev.com
