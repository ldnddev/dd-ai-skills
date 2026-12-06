# Review output format

Owner: Vor Loom (`dd-capture-review`). Every capture review ends in this format. It goes to the requesting agent by message. It is never posted as a GitHub comment unless Jared has said so.

## Verdict words

| Word | Means |
|---|---|
| **PASS** | Measured, within the rule, from a capture that passed the checklist. |
| **FAIL** | Measured, outside the rule. Include the number, the rule, and a proposed fix. |
| **NEEDS RECAPTURE** | The capture cannot support a verdict. Say which checklist item failed and exactly what to record instead. |

One verdict per check. No "mostly" and no "looks fine". Anything not measured is listed under **Unverified**, not given a verdict.

## Template

```markdown
# Capture review: <ticket or PR> (<build or head>)

Capture: <device model>, <build/commit>, <seed>, <scenario>, <date and time, America/Chicago>
Scale: <1 lp = N phone px>; play area <x range, y range>
Files: <raw capture names + sha256>  Evidence folder: <path>
Checklist: C1 PASS · C2 PASS · C3 N/A · C4 PASS · C5 PASS · ... (link: capture-checklist.md)

## Checks
| # | Check | Rule or spec | Measured | Verdict | Evidence |
|---|---|---|---|---|---|
| 1 | <what> | <spec number> | <number, unit, frame or log row> | PASS / FAIL / NEEDS RECAPTURE | <file in the evidence folder> |

## Findings
- <FAIL or NEEDS RECAPTURE items, with the fix or the recapture ask, in order of impact>

## Unverified
- <what was not measured and why: no phone capture, no log, dd_wcag not run, effect-off frame missing, ...>

## Leftovers (separate tickets, not part of this PR)
- <one line each, with a proposed title>

## Bottom line
<PASS / PASS with leftovers / FAIL / NEEDS RECAPTURE>. <One or two sentences a non-designer can act on.>
```

## Rules for the numbers

- Give the unit every time (lp, phone px, frames, ms). Convert phone px to lp with the capture's own factor.
- Quote a frame number, a log row or a file name for each measurement.
- Timings under 0.2 s come from the log (checklist C5). Say "log" or "video" next to each.
- Say whether a position is the **visual centroid** (what the eye sees) or the **game position** (the node origin). They are not the same (`lessons.md`). Report which one the rule is about.
- State the verdict for the check that was asked. Do not widen it.

## Evidence folder

One folder per review, named after the ticket or PR (for example `evidence/<ticket>-<name>/`):

- the native frames or crops each number came from, plus 2× nearest-neighbour copies if useful
- the aligned side-by-side, if any, and the alignment output
- the log excerpt for any timing under 0.2 s
- the report as `REPORT.md`

Raw captures are never edited or overwritten. No secrets, serials or account values in the folder.

## Leftovers

Anything found that is outside the check that was asked (a neighbouring look issue, an old bug, a nice-to-have) goes in **Leftovers** as a separate ticket title and one line. Do not fix it or fold it into the review.

## Who gets it

Send the report to the agent who asked, and to the chief of staff when they relayed the ask. State plainly in the first lines whether it passes, and what, if anything, waits on Jared (for example a phone check).
