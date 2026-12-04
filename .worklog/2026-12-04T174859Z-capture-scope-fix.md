# recall/05-capture: whole-project rules stay unscoped

**Their words:**
I don't think this is the real failure point. "We use minimal API endpoints in this project" isn't a file/class-specific rule, it's clearly a general rule for the whole project. Loading file-specific rules and querying them for general rules sounds like semantic pollution

**What I did:**
- I agreed: the fault was in the mem skill, not the digest. The "Where it applies" list said "pick the first that fits" and had no "whole project" option, so Claude invented `src/**`. The code already lists an unscoped decision at session start (`select.in_digest`), so it needed no change.
- I dropped my proposal to always index decisions.
- `solution/skills/mem/SKILL.md`: before choosing a scope, Claude first asks whether the rule is about the whole project (its stack, architecture or build). If it is, Claude records a `decision`, or a `principle` for the few rules that must always be in view, with no scope and no trigger. A rule is scoped only when the rule itself names files, code or commands. The file being edited when the rule was said is not its scope, and Claude never guesses a folder. A convention still needs a scope, as agreed.
- I ran the gates: 437 passed, 1 skipped.
- I reran the scenario headless with haiku on a fresh fixture:
  - Claude proposed a decision with "Scope: none, so it is listed at every session start".
  - After "Yes, record it.", Claude recorded the decision with no scope.
  - In a new session, asked directly, Claude knew the decision. It said the index line was cut short, so it couldn't give who or why from memory, and offered to read the full entry.
- I noticed two smaller things:
  - The index line holds only the id, kind and the first 60 characters of the text. It has no `said_by` and no `why`.
  - This time Claude wrote the decision without `[[rejected]]`. `mem` warned about that, and Claude offered to add it.

**Files changed:**
- `solution/skills/mem/SKILL.md`
- `.worklog/2026-12-04T174859Z-capture-scope-fix.md` (this entry)

**Where it stands:**
Done and verified. The recall/05 step is ready to commit when they ask. Not committed.
