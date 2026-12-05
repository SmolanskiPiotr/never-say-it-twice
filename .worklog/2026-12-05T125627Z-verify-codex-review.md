**Their words:**

code review from Codex:

[pasted: Codex's consolidated review of main at 1d5306d, seven findings, about 20 lines]

**What I did:**

- I read docs/handover.md and docs/design-notes.md, then checked each of the seven findings against the source on main. I changed no code.
- 1 (same id across kinds): real. `mem add` refuses a duplicate id only within its own kind file. Session state (shown, indexed, broken) and stats.json store bare ids, while `expired` already uses `kind:id`.
- 2 (trust guard misses `python3 <plugin>/bin/mem trust`): not real. I ran the guard regex against the exact command `command_for()` prints, and it matches. Indirect forms (`$MEM trust`, `python3 -m nsit.cli trust`) get past it. That is a limit of any regex guard, not the documented form.
- 3 (git discovery runs before the deadline): real. Two git calls with a 3 s timeout each, plus loading settings, run before `_deadline`, and PreToolUse has a 5 s timeout. It only matters with a very slow git.
- 4 (same-code ids collide): real. Slug plus a 40-character cut. Long commands that share their first 40 characters (one test target, different filters) merge into one suspicion, and the newer regex replaces the older one.
- 5 (untracked cap): real. Past 200 untracked files the fingerprint quietly leaves the rest out.
- 6 (a failed fingerprint loses the record): real. The record is popped before `_fingerprint`, and a None result drops it.
- 7 (damaged state is silent mid-session): real, but deliberate (suspects.py docstring). It is still at odds with "fail open, but loudly". Writes are atomic, so only an outside edit can damage the file mid-session.

**Files changed:** this log entry only.

**Where it stands:** waiting for the person to say which findings to fix, on a `wrapup/05-review` step branch.
