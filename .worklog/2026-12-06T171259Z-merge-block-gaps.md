# Check and merge the block-gap fix

**Their words:**

> Check and merge

**What I did:**
- I did the rules check: `claude plugin validate` passes, `vendor/` and `CLAUDE.md` are unchanged, and the version is raised to 0.15.15.
- Maintenance: ruff's complexity checks are clean on `shell.py` and `match.py`. There is still one noqa/broad except, and there are no new TODO/HACK markers.
- Consolidation: this is the seventh change to what command patterns see. It completes the wrapper list rather than fixing a recent fix, and the shape table now pins every form. `match.py` has 10 changes in the last 30 commits. Context size is unchanged.
- I merged `consolidate/07-block-gaps` into `main` as `12d0229`. The merge message holds the results, including the tests, the shape table and the haiku fixtures from the step.
- I committed the work-log entries.

**Files changed:** this entry; the merge brought in the step's changes.

**Where it stands:** done. `main` is at 0.15.15 and nothing is pushed. Tier 3 of the faster protocol (the recall benchmark) hasn't started.
