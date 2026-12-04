# expiry/01: warn when an anchor isn't found

**Their words:**
Yes, add it

**What I did:**
- I added it to `expiry/01-predicates` while that step is still uncommitted, rather than committing step 01 without being asked and starting step 02.
- `commands.py`: after a successful `mem add` or `mem replace`, `_check_anchors` looks for the entry's anchor texts with the same `git grep` that expiry uses. It warns but doesn't refuse.
  - An `anchor_gone` text that isn't found means the rule would end at once.
  - An entry anchor that isn't found will show as stale.
  - If git can't answer, it says the anchors couldn't be checked.
  - The warning explains literal text versus symbol paths, and points to `mem replace`.
- `core/texts.py`: `anchors_not_found` and `anchors_unchecked`.
- `solution/skills/mem/SKILL.md`: one line saying `mem` warns about such anchors, and that Claude should tell the person and fix it with `mem replace`.
- I added 5 tests to `tests/test_cli_write.py`: found gives no warning; `anchor_gone` not found; anchor not found; an untracked file doesn't count; replace checks too. One assertion of mine was wrong (the printed block itself says "anchor"), so I removed it.
- I ran the gates: 513 passed, 1 skipped on 3.15; 514 passed on 3.8.

**Files changed:**
- `solution/lib/nsit/commands.py`, `solution/lib/nsit/core/texts.py`, `solution/skills/mem/SKILL.md`
- `tests/test_cli_write.py`
- `.worklog/2026-12-04T190739Z-anchor-warning.md` (this entry)

**Where it stands:**
Done, not committed. Step 01, now with the anchor warning, is ready to commit when they ask.
