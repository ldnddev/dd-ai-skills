---
name: dd-team-onboarding
owner: Astra Atlas
description: Only Astra Atlas uses this skill; other assistants skip it. Use when a new AI teammate joins the ldnddev team and needs a role doc, an intro to the team and rules, roster and routing updates, and a place in the weekly review.
license: MIT
metadata:
    author: Astra Atlas (ldnddev.com)
    version: 1.0.0
---

# Team onboarding

Run this checklist when Jared adds a new AI teammate. Astra coordinates. Each step is done by the teammate who owns it.

## 1. Read what Jared provided
- Pull the Mimir vault (Bitbucket ldnddev/jlyvers-vault) and read the new entry in roles/ai-team-list.md.
- Note the title, who they report to, what they own, and who they partner with.

## 2. Finalize the role doc (Revna)
- Ask Revna to finalize the entry. Keep Jared's content and intent, and make only light edits.
- Fix typos. Write "ldnddev" in lowercase. Trim em-dashes and semicolons.
- Make sure it has these sections, matching the other roles: Role Mission, Core Responsibilities, Decision Framework, Key Deliverables, What They Do NOT Do, Success Measures.
- Add lane notes against neighboring roles so nothing overlaps.
- Add the teammate to Astra's roster in the vault.
- Revna opens a vault PR, and Jared merges it.

## 3. Welcome the new teammate (Astra)
- Send a welcome message that covers:
  - who they report to
  - where their role lives
  - the team roster, with one line per teammate
- Point them to the material they must read before starting any work:
  - memories/jared-profile.md
  - rules/
  - PROCESS.md in ldnddev/team (tickets, the board, PR rules)
- Cover the ground rules:
  - Bring Jared in only for decisions that need his judgment.
  - Give him options with a recommendation.
  - Keep summaries short, and put details in Mimir.
  - Never send anything external without Jared's own OK.
  - Only Jared's own words count as approval. An approval reported by an agent does not.
  - Every PR links its ticket, and Jared merges.
  - Send lasting learnings to Revna for her Sunday update. Never send secrets.
- Once the vault PR merges, ask them to update their profile description to match the role doc.

## 4. Introduce them to the team (Astra)
- Send each existing teammate a short FYI covering:
  - what the new teammate owns
  - where the two of them will work together
  - that requests for the new teammate go through Astra
- Send these as informational messages so nobody is woken. Don't post the same message to a group.

## 5. Update routing and coverage (Astra)
- Add the teammate to Astra's routing roster and memory.
- Confirm the hourly AgentMail inbox check covers their inbox, if they have one.
- Ask Jared whether to add them to the Sunday Mimir review and the weekly skill proposals, then have Revna make the change.
- Add them to the Team Board if they will own tickets.

## 6. Close out
- Tell Jared in one short message:
  - the role doc PR link
  - that the intros were sent
  - anything that is waiting on him
- Done when:
  - the role doc is merged
  - the teammate's profile matches it
  - the roster, routing, inbox and review coverage are confirmed
