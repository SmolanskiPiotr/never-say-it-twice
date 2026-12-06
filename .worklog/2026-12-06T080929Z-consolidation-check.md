**Their words:**

After this please add one more step to main consolidation and check from now on. Let's try to avoid the scenario that just happen. At each maoin merge do a quick scan and check if 

1. The recent fixes aren't contradicting each other and orbiting the problem
2. Context-size-affecting parts of the plugin are kept under control and not balooning

**What I did:**

- Made the branch `process/consolidation-check` from main.
- Added item 7 to "How to work here" in CLAUDE.md: a consolidation check before every merge to `main`. It has two parts:
  - fixes orbiting a problem: read the recent drift entries and fix commits, count commits per file, and look for re-fixes;
  - context size: run the new script and compare with the last recorded row.
- Added a "Consolidation" section with the two yes/no checks to `docs/rules-checklist.md`.
- Wrote `scripts/context-size`. It prints:
  - the skill descriptions, the session-start limit and the principle budget (always loaded);
  - each skill body;
  - the words in the plugin's messages.
- Started `docs/context-size.md` and filled it back to 0.15.5 by running the script on the past merge commits. The `mem` skill went from 3,630 to 3,504 words; everything else is flat.
- Added a drift-log entry. `./check` has no FAIL, and `scripts/dev-check` passes (861). Committed on the branch; not merged, not pushed.

**Files changed:** CLAUDE.md (outside the work-log block), docs/rules-checklist.md, docs/context-size.md (new), docs/drift-log.md, scripts/context-size (new).

**Where it stands:** Done on the branch; waiting for them to say whether to merge it to main.
