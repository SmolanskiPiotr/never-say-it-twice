**Their words:**

fix all the real ones, document why you don't think 2 is real

**What I did:**

- I created the step branch `wrapup/05-review` from main.
- 1: `mem add` now refuses an id another kind already uses. Session state (shown, indexed, broken) and stats.json now name entries `kind:id`. I updated the tests that expected bare ids and added a regression test.
- 3: the hook runner's internal deadline now covers finding the repo. It starts with the event's default and switches to the project's own deadline, counted from the start. I added a test with a slow git.
- 4: same-code suspicion ids end in an 8-character hash of the full command.
- 5: past the untracked-file cap, the fingerprint is None.
- 6: the fingerprint is taken before the pending failure is consumed, so an unknown fingerprint keeps the failure.
- 7: a damaged ledger or failed_runs.json is now raised up to the failure and Stop hooks. They tell the person once per session (`suspects.guarded` / `suspects.damaged`); `Unreadable` now carries the file name.
- I checked that every new test (8 in all) fails without the fix.
- I wrote docs/code-review.md: every verdict, plus why finding 2 isn't real, with the commands I ran against the guard.
- I updated architecture.md (wrapper step, two new failure-table rows), the README (the untracked cap) and the mem skill (the id form), and added a drift-log entry. Version 0.11.2.
- scripts/dev-check passes (671 tests), the Python 3.8 run passes (672), and ./check has no FAIL (one WARN: this uncommitted log entry).

**Files changed:** README.md, docs/architecture.md, docs/drift-log.md, docs/code-review.md (new), solution/.claude-plugin/plugin.json, solution/skills/mem/SKILL.md, solution/lib/nsit/{commands.py, core/settings.py, core/suspicions.py, core/texts.py, hooks/common.py, hooks/enforce.py, hooks/failures.py, hooks/pre_tool_use.py, hooks/runner.py, hooks/same_code.py, hooks/session_start.py, hooks/stop.py, hooks/suspects.py, io/failed_runs.py, io/git.py, io/stats.py, io/suspicions.py}, tests/{test_checks.py, test_cli_write.py, test_doctor.py, test_enforce.py, test_hook_wrapper.py, test_pre_tool_use.py, test_same_code.py, test_session_start.py}, plus this entry.

**Where it stands:** done but not committed, waiting for the person to say commit. Not merged to main: the full review step (README read-through, more testing) and the pre-merge rules check and fixture try come first.
