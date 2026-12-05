**Their words:**

Start step 2

**What I did:**

- Made the branch `consolidate/02-replace-flags` from main.
- Replaced `history.superseded`, `merged` and `widened` with one function, `history.carried(old, new, absorbed, stands)`. The store's three-way branch is now one line: a merge always stands.
- Made `--merged-from` and `--renamed-from` usable together (a merge into a new id). A merge can't take in the rule it renames. A merge now keeps the stored `source` and says so, as a widening already did.
- Updated the CLI help, the refusal that names how to merge and rename, and the design notes.
- Rewrote the skill's "Changing a rule" section as two questions (550 → 425 words) and added a test that caps the skill at 3,550 words.
- Updated the history and skill tests and added tests for rename plus merge, for merging the renamed rule, and for a merge keeping its source. `scripts/dev-check`: 860 passed, 1 skipped, also on Python 3.8.
- Raised the version to 0.15.7, and added a drift-log entry, a handover status and "done" in the review.
- Committed on the branch. Not merged, not pushed.

**Files changed:** solution/lib/nsit/core/history.py, solution/lib/nsit/io/store.py, solution/lib/nsit/commands.py, solution/lib/nsit/cli.py, solution/lib/nsit/core/texts.py, solution/skills/mem/SKILL.md, solution/.claude-plugin/plugin.json, tests/test_history.py, tests/test_skills.py, docs/design-notes.md, docs/drift-log.md, docs/handover.md, docs/consolidation-review.md.

**Where it stands:** Step 2 is done on the branch. It is not tried in a real Claude session yet, and not merged: merging needs the rules check and a scenario pass. A design choice is waiting for the person: merges now keep the old `source`.
