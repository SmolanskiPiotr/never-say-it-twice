# Check and merge trial tier 3

**Their words:**

> Check and merge

**What I did:**
- I did the rules check: no change to `solution/` or `CLAUDE.md`, so no version raise.
- Maintenance: ruff is clean on `scripts/recall` and `scripts/scenarios`, and the full gate passes (1,026 tests). The one `noqa` (E402) is the import that lets the benchmark reuse the scenario scorer's transcript readers instead of copying them.
- Consolidation: no fix here. The benchmark's four first-run mistakes are in the drift log. Context size is unchanged.
- I merged `test/recall-bench` into `main` as `eadefd9`, with the results in the message.
- I committed this entry and the previous one.

**Files changed:** this entry; the merge brought in tier 3.

**Where it stands:** done. All three tiers of the faster protocol are on `main` at plugin 0.15.15, and nothing is pushed. The silent-quirk decision is still theirs.
