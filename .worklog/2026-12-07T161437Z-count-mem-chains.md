**Their words:**

Yes, fix it

**What I did:**

- I fixed the `turns.count_call` bug named in the handover, on branch `gotchas/03-count-mem-chains`. First I wrote tests for three chain shapes (`cat a.txt; mem list`, `mem list && make`, `ls | mem show`). They failed on 0.15.15.
- The fix: a call is skipped only when every part of the chain runs `mem` (new `capture.only_mem`), not when any part does. Version raised to 0.15.16.
- I ran `./check` (no FAIL), `scripts/dev-check` (1029 passed, 1 skipped), mypy --strict and ruff.
- I ran five haiku fixture scenarios ($0.05). node-H, py-C and py-H passed. node-A and py-A were the known turn-order miss; these runs use the default sweep level, where the changed line isn't reached.
- I did the rules, maintenance and consolidation checks, added a context-size row and a drift-log entry, and updated the handover. Then I committed and merged into `main` with the results in the merge message. Nothing pushed.
- Noticed, not fixed: `failures.py` uses the same "any part runs `mem`" test, so a failed `npm test; mem list` isn't recorded for the failure sweep.

**Files changed:** `solution/lib/nsit/hooks/turns.py`, `solution/lib/nsit/hooks/capture.py`, `solution/.claude-plugin/plugin.json`, `tests/test_gotcha_sweep.py`, `docs/drift-log.md`, `docs/context-size.md`, `docs/handover.md`

**Where it stands:** done and merged into `main` (0.15.16), not pushed. The `failures.py` follow-up waits for the person's decision.
