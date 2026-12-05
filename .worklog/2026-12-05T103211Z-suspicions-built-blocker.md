# The suspicions ledger built; masked exit codes block it

**Their words:**

> 1+3

**What I did:**
- **suspicions/01:** added the no-pipes line to the skill and CLAUDE.md block (51bcff4). A headless try showed Claude still piped.
- **suspicions/02 (3488143):** the pure ledger, the locked JSON store, `mem suspect` (`--dismiss`, `--drop`), `mem suspicions` and the status count. I lowered `raise_at` to 10 after the 1-in-4 test showed 15 was too slow.
- **suspicions/03:** the hooks (sightings, clean runs, session decay, one raise per session), the skill section with a tested example, README and architecture text, and a widened line that also covers `; echo $?`. Gates pass on 3.15 and 3.8 (628).
- **Headless runs:**
  - four nothing-to-keep runs at the default level: nothing proposed, empty ledger;
  - two flaky-build scenarios: the first was my design mistake (a fixable race in a repo script); in the second, Claude found the race, but no hook saw a failure, because every build hid its exit code.
  - I counted it: 66 of 89 build/test commands today hid their exit code.
- I committed step 03 with the DoD marked unmet and stopped for their decision.

**Files changed:** solution/lib/nsit/core/suspicions.py, solution/lib/nsit/io/suspicions.py, solution/lib/nsit/suspect_command.py, solution/lib/nsit/hooks/suspects.py (new), solution/lib/nsit/core/settings.py, solution/lib/nsit/core/texts.py, solution/lib/nsit/core/failures.py, solution/lib/nsit/hooks/failures.py, solution/lib/nsit/hooks/events.py, solution/lib/nsit/hooks/stop.py, solution/lib/nsit/hooks/session_start.py, solution/lib/nsit/io/session.py, solution/lib/nsit/read_commands.py, solution/lib/nsit/cli.py, solution/lib/nsit/init_command.py, solution/skills/mem/SKILL.md, tests (test_suspicions.py, test_suspect_hooks.py new; test_skills.py, test_gotcha_sweep.py), README.md, docs/architecture.md, docs/plan.md, docs/design-notes.md, docs/drift-log.md.

**Where it stands:** blocked on their decision about masked exit codes. suspicions/03 is committed, not merged, not pushed.
