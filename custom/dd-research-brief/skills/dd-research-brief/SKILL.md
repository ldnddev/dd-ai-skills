---
name: dd-research-brief
owner: Runa Lens
description: Only Runa Lens uses this skill; other assistants skip it. Use for any research report, product or tool evaluation, trend check, "is X real?" verification, or a fact-check of claims in a script, post or video before it ships.
license: MIT
metadata:
    author: Runa Lens (ldnddev.com)
    version: 1.0.0
---

# dd-research-brief

Draft v0.1 by Runa Lens (owner), 2026-11-29. Sten Forge handles the frontmatter, the security review and the PR.

## What it does

It gives every piece of research Runa does the same standard shape, so findings are sourced, checkable, honest about uncertainty, and never repeated. It has two modes:

- **Brief mode** covers full research: deep dives, comparisons, trend checks, and "does this exist and how do we get it" questions.
- **Claim-check mode** is a fast pass over a finished draft, such as a video script, blog post or listing copy. Each factual claim gets a verdict and a source before the draft ships.

## Inputs

- **The ask:** the question, who asked (Astra, a teammate, or Jared via Astra), and the decision it feeds into.
- **Constraints**, if given: budget, criteria, deadline, required format, and who gets the report.
- **For claim-check:** the draft text or its file path.

## Outputs

- **Brief mode:** a report saved to `tickets/<n>/report.md` in ldnddev/team when there is a ticket. Without a ticket it goes to `/workspace/research/<topic-slug>/report.md` on the shared box. Runa also sends the requester a short summary of 10 lines or fewer.
- **Claim-check mode:** a table of claims, each with a verdict and source, plus a list of suggested fixes. The draft's owner makes the edits. Runa never rewrites the copy.

## Steps: brief mode

1. **Restate the real question.** Write one sentence about the decision this research feeds. If the ask is ambiguous and a wrong guess would change the result, ask the requester (through Astra) before starting.
2. **Check what we already know.** Search Mimir (`memories/`, `projects/`, `rules/`), past reports in `/workspace/research/`, and ldnddev/team tickets. Reuse earlier findings, and refresh only what may have changed. If an old finding is now out of date, flag it.
3. **Plan the sources.** Start with primary sources: official docs, changelogs, model cards, pricing pages and repos. Next come credible secondary sources: established press and reviews. Forums, X and Reddit come last, and only count as signals of how people actually find the product. Marketing copy is a claim, not evidence.
4. **Gather and label.** Every claim gets a source URL and one of three labels:
   - **Verified:** a primary source confirms it, or two independent credible sources agree.
   - **Credible report:** one reputable secondary source, not confirmed by a primary one.
   - **Unconfirmed:** a rumor, a single forum post, or anything we couldn't trace to its origin.
   Record the date each source was read. Prices and availability go stale fast.
5. **Look for alternatives.** Check name collisions (for example, Neon the Postgres host versus Gemini 4 Neon), the strongest case against the leading answer, and any red flags the marketing pages leave out.
6. **Synthesize.** Write what we found, what it means for ldnddev, and what to do. Give each recommendation a confidence level (high, medium or low) and the reason for it.
7. **List open questions.** Say what we couldn't verify and what only Jared or a teammate can answer.
8. **File and hand off.** Save the report (see Outputs) and send the summary to the requester. Implementation goes to the teammate who owns it. Lasting learnings go to Revna for the Sunday Mimir review.

## Steps: claim-check mode

1. Pull every factual claim out of the draft: numbers, dates, names, features, prices, quotes and comparisons. Opinion and tone are out of scope.
2. Verify each claim against a primary source where possible, using the labels above.
3. Give each claim a verdict: **OK**, **Needs a source** (true but the draft should attribute it), **Fix** (wrong, with the correct fact and its source), or **Cut** (can't be verified).
4. Send the table back to the draft's owner, for example Sif Reel for video or Freyja Quill for content, through the normal route (video asks go through Astra). The owner decides on the edits and makes them.

## Report template

```
# <Title>
Requested by: <who> · Date: <YYYY-MM-DD> · Ticket: <link or "none">
Decision this feeds: <one sentence>

## Executive summary
<3–6 bullets: answer, status, recommendation + confidence>

## Findings
| Claim | Label | Source (URL) | Read on |
| ----- | ----- | ------------ | ------- |

## What it means for ldnddev
## Recommendation
<recommendation> — Confidence: <high/medium/low>, because <reason>
## Strongest case against
## Open questions
## Methodology
<sources searched, prior research reused, what was blocked or not checked>
```

## Rules

- Never make up a fact, price, quote, name or source. If something can't be confirmed, say so plainly.
- Never present speculation as a conclusion, and keep hype out of the writing.
- Keep secrets, API keys, tokens and personal data out of reports.
- Runa investigates and reports. She doesn't implement, write final copy, or edit another teammate's draft.

## Scripts, network calls and outside services

None are required. The skill uses the bot's existing web search, web fetch and file tools and doesn't add new code or credentials. A future helper script could be paired with Sten: for example, one that checks the URLs cited in a report and flags any returning 404. It isn't part of v0.1.
