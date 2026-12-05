**Their words:**

[pasted: Codex's recheck of the security fixes, about 10 lines: approval-command injection fixed, guards not a sandbox, `mem show` and `mem list` still print entries holding hard secrets, prompt injection and heuristic scanning remain residual risks]

**What I did:**

- The paste carried no instruction of the person's own, so I acted on what it raised: the `mem list` / `mem show` gap. It was the follow-up I had noted last turn.
- I confirmed the gap in read_commands.py.
- I moved the hard-secret filter from hooks/common.py to `Store.holding_secrets`, so the hooks, `mem list` and `mem show` share it.
- `mem list` (also `--full` and `--kind`) leaves such entries out and adds a "withheld" line naming the file, entry and kind of secret. `mem show` refuses with that line. Neither prints the value. `/principles` and `/gotchas` go through `mem list`, so they are covered too.
- I added 2 tests and checked that they fail without the fix.
- I updated the README, docs/code-review.md (a recheck section), the drift log, and the version (0.11.4).
- scripts/dev-check passes (691), the Python 3.8 run passes (692), and ./check is all good.
- The other points in the recheck restate the residual risks already written up in code-review.md, so I changed nothing for them.

**Files changed:** README.md, docs/code-review.md, docs/drift-log.md, solution/.claude-plugin/plugin.json, solution/lib/nsit/{io/store.py, hooks/common.py, read_commands.py, core/texts.py}, tests/test_init_and_read.py, plus this entry.

**Where it stands:** done, not committed.
