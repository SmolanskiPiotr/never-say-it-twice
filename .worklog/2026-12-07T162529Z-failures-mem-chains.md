**Their words:**

Yes, fix it too

**What I did:**

- I looked at how a chain's exit code works and found my earlier example was wrong: `npm test; mem list` exits with `mem`'s code, so it never reached the failure hook. The calls actually dropped were a failed `mem list; npm test` and a successful `npm test && mem list` after a failure.
- On branch `gotchas/04-failures-mem-chains` I wrote tests first; three new cases failed on 0.15.16. Then I changed `failures.py`. A failed chain is skipped only when `mem` could have set its exit code (new `capture.mem_may_set_exit`). A successful chain is noted as what worked unless it only runs `mem`.
- The full suite caught a problem in my first version: it read `mem`'s printed exit code (`mem add …; echo "exit=$?"`). I kept the existing rule that `mem`'s output is never read.
- 1036 tests pass, plus ruff and `./check`. Five haiku fixtures ($0.04): four pass, py-A is the known turn-order miss.
- I added a drift-log entry (with a correction to the previous one), a context-size row and a handover update. Then I committed and merged into `main` as 0.15.17. Nothing pushed.

**Files changed:** `solution/lib/nsit/hooks/capture.py`, `solution/lib/nsit/hooks/failures.py`, `solution/.claude-plugin/plugin.json`, `tests/test_failures.py`, `docs/drift-log.md`, `docs/context-size.md`, `docs/handover.md`

**Where it stands:** done and merged into `main` (0.15.17), not pushed.
