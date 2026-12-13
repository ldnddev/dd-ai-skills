# dd-blogs

Owner: Freyja Quill. Only Freyja Quill uses this skill. Other assistants skip it.

Copy workflow for ldnddev.com blog posts. The site is built with dd_siteforge, which generates the HTML, head tags, sitemap, search index and FAQ schema. This skill writes the words and the page fields dd_siteforge consumes, and nothing else. It never builds, publishes, pushes or commits.

**Documentation only.** No scripts, hooks, `install.sh`, `package.json` or network calls.

## Install - Claude Code plugin

```bash
/plugin marketplace add ldnddev/dd-ai-skills
/plugin install dd-blogs@dd-skills
```

For other agents, copy `skills/dd-blogs/` (SKILL.md) into the skill library. There is no `install.sh`, because nothing needs to run.

## What it produces

A single `post.md` handoff: page fields (slug, titles, description, Open Graph, hero alt text), a CommonMark body with the byline and sign-off, end CTA copy, blog index card copy, optional FAQ, and an Open items list. Optional `social.md` with 3 X posts and 3 LinkedIn posts. Every draft passes `dd-voice-check` before handoff.

## Not in this skill

HTML, JSON-LD (BlogPosting and BreadcrumbList stay with the builder for now), sitemap entries, hero images, the author box and publish steps.

## Files

- `skills/dd-blogs/SKILL.md` - the workflow

## Version history

- **3.0.0** - Rewritten for dd_siteforge. Removed the HTML templates, JSON-LD and sitemap output, `blog_helper.py`, `install.sh` and the dd-framework component steps. FAQ is optional and length follows the topic.
- 2.x - Standalone `index.html` generator.
