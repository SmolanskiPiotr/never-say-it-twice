# gotchas/02: sweep levels

**Their words:**

> Commit, start 02

**What I did:**
- I committed gotchas/01 with the plan update (cd39e47) and made the branch `gotchas/02-sweep-levels`.
- I built the levels:
  - the `[gotchas] sweep` setting (word choices are checked), with the choices shown in `settings.toml`;
  - a per-turn count of Bash/Edit/Write calls, written only at the higher levels, with `mem` calls skipped;
  - the narrow "did you **confirm** a gotcha, with evidence; no is the expected answer; don't investigate" question at Stop, which the failure sweep replaces when it runs;
  - one line in the CLAUDE.md managed block;
  - a README section with each level and its cost;
  - an architecture note.
- I refactored the settings check so it stayed within the lint limits, without adding a `type: ignore`.
- I wrote 13 new tests. The gates pass on 3.15 and 3.8 (597).
- I ran five headless haiku scenarios. My script broke twice, I fixed it, and on the third run:
  - the catch scenario proposed the gotcha at `long_turns`;
  - four nothing-to-keep scenarios at `all_turns` gave 0 proposals and no busy work.
- I recorded everything in the drift log.

**Files changed:** solution/lib/nsit/core/settings.py, solution/lib/nsit/core/texts.py, solution/lib/nsit/hooks/stop.py, solution/lib/nsit/hooks/turns.py (new), solution/lib/nsit/hooks/events.py, solution/lib/nsit/io/session.py, solution/lib/nsit/init_command.py, tests/test_gotcha_sweep.py (new), tests/test_settings.py, README.md, docs/architecture.md, docs/drift-log.md.

**Where it stands:** done, not committed. The DoD is met. The ledger steps (03–04) wait for their decision on whether to build them before hand-in.
