**Their words:**

Yes, start step 1

**What I did:**

- Made the branch `consolidate/01-shell-chains` from main.
- Wrote `solution/lib/nsit/core/shell.py`, one reader for shell command lines. It knows about quotes, `$( )`, backticks, here-documents (lines read by a shell count as commands, other bodies don't), redirections like `2>&1`, comments, and `export` carried along the chain. I moved `bare_command` into it.
- Moved command matching, suspicion matching, pipeline detection and `mem` detection (capture, failures, turns, PreToolUse) onto it, which removed 3 regex splitters.
- In PreToolUse, a chain's `mem` parts are now left out instead of the whole chain skipping the rules.
- Added `tests/test_shell.py` and regression tests in test_match, test_enforce and test_capture for the three defects. With a path-limited `git stash` of `solution/`, popped at once, I confirmed that they fail on 0.15.5.
- Ran `scripts/dev-check`: 857 passed, 1 skipped, ruff and mypy clean, the Python 3.8 run passed. `./check` has no FAIL.
- Raised the version to 0.15.6, added a drift-log entry (I wrote a small reader instead of `shlex`, with the reasons) and a handover status, and marked step 1 done in the review.
- Committed on the branch. Not pushed, not merged.

**Files changed:** solution/lib/nsit/core/shell.py (new), solution/lib/nsit/core/match.py, solution/lib/nsit/core/suspicions.py, solution/lib/nsit/hooks/capture.py, solution/lib/nsit/hooks/failures.py, solution/lib/nsit/hooks/pre_tool_use.py, solution/lib/nsit/hooks/turns.py, solution/.claude-plugin/plugin.json, tests/test_shell.py (new), tests/test_match.py, tests/test_enforce.py, tests/test_capture.py, tests/test_failures.py, docs/drift-log.md, docs/handover.md, docs/consolidation-review.md.

**Where it stands:** Step 1 is done and committed on the branch. It is not yet tried in a real Claude session, and not merged: merging needs the rules check and a try of the plugin on the fixture project. I left the untracked `.worklog/2026-12-05T224151Z-merge-loop-run-8.md` from another session alone.
