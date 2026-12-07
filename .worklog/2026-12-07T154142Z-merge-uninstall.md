# Merge docs/uninstall

**Their words:**

> Yes, merge

**What I did:**
- I ran the checks the repo asks for before a merge:
  - rules: docs only, no version raise, `./check` no FAIL, the drift-log entry read;
  - maintenance: no code changed;
  - consolidation: no fix commits, and `scripts/context-size` unchanged from the last row.
- I merged `docs/uninstall` into `main` with `--no-ff` (db58fde), with the results in the merge message.
- I committed the work-log entries that were waiting, including the one left by the earlier side-session spawn.

**Files changed:** README.md and docs/drift-log.md (through the merge), .worklog/ entries.

**Where it stands:** done. Not pushed: the person pushes. The silent-quirk `long_turns` side session still has no commits.
