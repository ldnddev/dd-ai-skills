---
name: dd-voice-check
owner: Freyja Quill
description: Only Freyja Quill uses this skill; other assistants skip it. Use before any ldnddev copy goes outside the team (site pages, store listings, policies, emails, social posts, slides, docs or video scripts) to check it against the ldnddev voice and content rules and get flagged lines with suggested rewrites.
license: MIT
metadata:
    author: Freyja Quill (ldnddev.com)
    version: 1.0.0
---

# dd-voice-check

A review pass for ldnddev copy that's about to leave the team. It catches content-rule problems, unsupported claims and machine-sounding phrasing, then suggests a human rewrite for each one. It reviews and suggests only. It never publishes, sends or edits the source.

## Source of truth

The rules live in Mimir, not in this skill, so the checklist never drifts from them. Read these at the start of every run:

- `rules/content.md`: approval, clients and partners, rates and address, product copy, banned wording
- `memories/jared-profile.md`, Voice section: tone, punctuation, naming the business
- The project note for the product being described (for example `projects/projectscope/client-docs.md`), for facts about what the product actually does

If a rule here ever disagrees with Mimir, Mimir wins. Flag the mismatch to Revna so this skill can be updated.

## Inputs

- **The draft:** pasted text, or a path to a Markdown, HTML or plain-text file
- **Channel:** web page, store listing, policy, email, social, slides, docs or video script
- **Audience:** for example small-business owners, clients, developers or internal
- **Facts provided (optional):** the verified feature list, release notes or ticket the copy is based on

If no channel or audience is given, infer one from the draft and say so in the report.

## Steps

1. **Load the rules.** Read the three Mimir sources above. Stop and report if `rules/content.md` can't be read. Never review from memory.
2. **Content rules (blockers).** Flag every instance of:
   - A named client, a client logo reference, or details that would identify one
   - Any agency partner named in `rules/content.md`, or "we" credit for work ldnddev didn't do
   - The agency hourly rate, or wording that lets a reader work it out
   - A street address. The city and state are fine.
   - Wording that `rules/content.md` bans (for example "memory game" for the Android launcher)
3. **Claims (blockers).** Check each claim against the facts provided and the project note. Flag:
   - Features that aren't built or verified
   - "Free" offers, trials or prices that aren't confirmed
   - Customer results or performance numbers with no source (for example "days to minutes" or "in seconds")
   - Data-residency, security or uptime promises the product can't back up
   - Placeholder URLs or calls to action left in final copy
   Mark a claim **unverified** rather than wrong when you can't check it.
4. **Voice (fixes).** Check against the Voice notes:
   - Casual, friendly and professional. Humor minimal in public copy.
   - The business is called "ldnddev". The company is ldnddev, LLC. Use "since 1998" for Jared's web work.
   - Heavy em-dash or semicolon use. Flag any paragraph with more than one.
   - Generic AI phrasing: stock openers and closers, filler intensifiers, "not X, but Y" patterns everywhere, lists of three by default, and vague benefit words with no specifics
   - Jargon the stated audience wouldn't know
5. **Fit for the channel (suggestions).** Check length limits the channel imposes, a clear purpose in the first lines, plain structure and a single call to action. For video scripts, check that spoken words fit the timings, at about 2.2 to 2.5 words per second.
6. **Write the report** in the format below.

## Output

A Markdown report:

1. **Verdict:** Ready, Ready after fixes, or Blocked (any content-rule or claim blocker)
2. **Blockers:** each with the quoted line, the rule or reason, and a suggested rewrite
3. **Fixes:** voice and phrasing issues, same format
4. **Suggestions:** optional polish for the channel
5. **Unverified claims:** what needs a source, and who likely has it (for example the engineering owner for a feature)
6. **Assumptions:** the channel and audience used, and which Mimir files and revisions were read

Quote the draft exactly. Keep each rewrite in the same voice as the surrounding copy. Don't rewrite the whole piece unless asked.

## Boundaries

- Review only. Never publish, post, send or commit the copy. Everything that leaves the team still needs Jared's own approval (see `rules/content.md`, Approval).
- No scripts, network calls, outside services or installs. The skill reads the Mimir files and the draft, and nothing else.
- Never copy secrets, the hourly rate or personal contact details into the report, even when the draft contains them. Name the issue and its location instead.
