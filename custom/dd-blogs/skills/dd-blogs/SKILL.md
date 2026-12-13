---
name: dd-blogs
owner: Freyja Quill
description: Only Freyja Quill uses this skill. Other assistants skip it. Use when writing or revising an ldnddev.com blog post, to turn a brief into a fact-checked, voice-checked draft in the exact fields dd_siteforge consumes, plus optional social posts. Draft only. It never builds, publishes or pushes the page.
license: MIT
metadata:
    author: Freyja Quill (ldnddev.com)
    version: 3.0.0
---

# dd-blogs

Writes the words for an ldnddev.com blog post and hands them over in the shape dd_siteforge expects. The site is built with dd_siteforge, which generates the HTML, head tags, sitemap, search index and FAQ schema. This skill writes copy and page fields only. It never produces markup.

## Source of truth

Read these at the start of every run. If this skill disagrees with Mimir, Mimir wins.

- `rules/content.md` (approval, clients and partners, rate and address, product copy)
- `memories/jared-profile.md`, Voice section (tone, punctuation, naming the business)
- The project note for anything the post describes (for example `projects/projectscope/client-docs.md`), and the repo or release notes for features
- A read-only copy of the site's `site.json` (Bitbucket `ldnddev/www.ldnddev.com`), to see existing `blog/...` pages for cross-links and tone

## Inputs

- **Topic and one-sentence takeaway**
- **Audience** (for example small-business owners, developers, clients)
- **CTA.** Default is "Let's Talk" to `/contact-us/`. Say if the post needs a different one.
- **Publish date.** Default is the day Jared approves it.
- **Companion assets (optional):** video, screenshots, a verified feature list. Image and video files come from Vor or Sif, not from this skill.
- **Keyword hints (optional):** from Leif. Work them in naturally. Never stuff.

If the takeaway or audience is missing, infer them, say so in Open items, and carry on.

## Steps

1. **Ground the facts.** List every product, number, date or quote the post will use, with its source. Verify each claim against the project note, repo or release notes. For outside facts, use web search and name the source in the post. Don't invent results, stats, prices or customer outcomes. Anything unverified goes in Open items, not in the post.
2. **Outline.** Pick a slug (kebab-case, short) and 4 to 8 H2 sections. Choose 2 or 3 existing `blog/...` pages worth linking, written as `/blog/<slug>/`.
3. **Draft in the ldnddev voice.** Follow the Voice section in Mimir. Blog craft on top of that:
   - Open with the reader's problem, not with ldnddev.
   - "We" for ldnddev, "you" for the reader. Credit ldnddev only for work it did.
   - One idea per section, concrete examples, no filler openers or closers.
   - No em-dashes or semicolons in titles, byline, or body.
   - Length follows the topic. Live posts run roughly 650 to 2,500 words, and product launch posts about 2,100 to 2,500. Flag anything over 2,500.
4. **Fill the page fields** (format below). Titles and descriptions are for people first.
5. **Run `dd-voice-check`** on the full handoff. Fix every blocker and voice fix. Note any suggestion you chose not to apply.
6. **Save and hand off.** Write `post.md` to a task folder such as `/workspace/blog-<slug>/`, and send it to Astra for Jared's review.

## Handoff format

One file, `post.md`. Use plain CommonMark in the body. No HTML, no JSON-LD, no sitemap snippet, no CSS or class names.

```markdown
---
slug: blog/<slug>
title: <page label and hero H1>
meta_title: <title> | ldnddev
meta_description: <up to 160 characters>
og_title: <usually meta_title>
og_description: <usually meta_description>
publish_date: YYYY-MM-DD
hero_subtitle: <optional>
hero_image_alt: <what the image shows, not "hero image">
hero_image_lg: <1920x1080 file for the post hero, subject on the right, left half clear>
hero_image_sm: <1024x576 file for the /blog/ index card, composed full frame>
hero_cta: Let's Talk -> /contact-us/
---

## Body

*By Jared Lyvers, ldnddev | Month D, YYYY*

## <First H2>

...

*Until next time, Jared Lyvers*

## End CTA

- title: <5 to 9 words, tied to the post>
- subtitle: <short>
- copy: <1 to 2 sentences>
- button: Let's Talk -> /contact-us/

## Blog index card

- title:
- subtitle:
- copy: <one line>
- link label: <2 to 3 words>
- image: hero_image_sm
- image alt: <what the card image shows>

## FAQ (optional)

Q/A pairs, 2 to 4 sentences each. Use them for product and launch posts. The builder turns them into an accordion, and dd_siteforge adds the FAQ schema.

## Open items

Unverified claims, assumptions, questions for Jared, and the builder notes below.
```

What the builder does with it (so this skill doesn't): the hero H1 comes from `title`, so the body starts at H2. Each H2 section becomes its own rich_text block with a divider, as on the live posts. The head tags, canonical URL, Open Graph and Twitter tags, sitemap, search index and `robots` are generated at export. Images are placed from `./source/images/` or the CDN.

Hero images are made by Vor, not by this skill. Each post needs two, and they are composed differently:

- `hero_image_lg` is 1920x1080. It is the post hero. The H1 card overlays the left half, so keep the subject on the right and the left half clear.
- `hero_image_sm` is 1024x576. It is the `/blog/` index card image. It is composed separately as a full-frame image, not a downscale of `-lg`, and has no empty left half.

Name both files in the frontmatter when they exist. If either is missing, say so in Open items.

Video fits the hero (YouTube or Vimeo link, or local MP4 with poster) or a banner. A rich_text body can't hold one without raw HTML, so say in Open items which slot you want.

## Social posts (when asked)

Write `social.md` next to `post.md`: 3 X posts under 280 characters including the link, and 3 LinkedIn posts, each with a different angle. One link each, at most 2 hashtags, nothing that isn't in the post. Use the canonical host `https://www.ldnddev.com/blog/<slug>/`. Run `dd-voice-check` on them too.

## Boundaries

- Draft only. Never publish, post, send, push or commit. Nothing leaves the team without Jared's own approval. An agent relaying approval doesn't count (`rules/content.md`).
- Don't edit `site.json`, run dd_siteforge, or touch the ldnddev.com repo. Jared or the builder imports the draft.
- Don't write the author bio box, the BlogPosting or BreadcrumbList JSON-LD, hero images or sitemap entries. Those belong to the builder, Vor and Leif.
- No client names, agency partners, hourly rate or street address ("Chelsea, AL" is fine). Don't copy secrets into the post.
