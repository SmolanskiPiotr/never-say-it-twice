# Reading hidden exit codes; suspicions merged (0.10.0)

**Their words:**

> Yes, build read

**What I did:**
- On `suspicions/04-read-exit-codes`, I built reading a non-zero exit code that a command echoes itself (`; echo "EXIT: $?"`, `${PIPESTATUS[0]}`). It's only read when the command echoes `$?`/PIPESTATUS, and `mem` is skipped.
- I added tests, README, architecture and design notes.
- I ran headless scenarios on fixture copies:
  - a visible race (caught and proposed as a gotcha);
  - the four nothing-to-keep runs (0 proposals, empty ledger);
  - a closed-source flaky tool over 10 sessions with state kept.
- The 10-session run found four more problems, which I fixed with tests: wrapped and plain reruns didn't count as the same command; compound commands didn't match a suspicion; the raise came a session late; Claude guessed the `mem suspect` format. It also showed the raise text needed a "dismiss if nothing found" line.
- After the fixes, the full loop worked: a suspicion was noted, recognised and bumped, raised with one question, and investigated on "yes".
- I ran the merge prep (maintenance pass unchanged, validate, `./check`, version 0.10.0) and merged `suspicions` into main with `--no-ff` (4368083).
- I updated the handover status and follow-ups.

**Files changed:** solution/lib/nsit/core/failures.py, solution/lib/nsit/core/suspicions.py, solution/lib/nsit/core/texts.py, solution/lib/nsit/hooks/failures.py, solution/lib/nsit/hooks/suspects.py, solution/lib/nsit/hooks/stop.py, solution/.claude-plugin/plugin.json, tests/test_printed_exit_codes.py (new), tests/test_suspect_hooks.py, README.md, docs/architecture.md, docs/design-notes.md, docs/drift-log.md, docs/handover.md.

**Where it stands:** done. `suspicions` is on main as 0.10.0, not pushed. What's left is the person's: the demo video, making the repo public, and pushing.
