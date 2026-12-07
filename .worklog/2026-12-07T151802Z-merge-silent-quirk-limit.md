# Check and merge the silent-quirk limit

**Their words:**

> Check and merge

**What I did:**
- I did the rules check: the branch changes only `README.md`, `docs/recall.md` and `docs/drift-log.md`, so no version raise. `./check` has no FAIL; its one WARN was two uncommitted work-log entries, committed here.
- Maintenance: no code changed. Consolidation: no fix commits, and the context size is unchanged, so I added no row.
- I merged `docs/silent-quirk-limit` into `main` as `ae6fe77`, with the results in the message.
- I committed this entry and the two earlier uncommitted ones.

**Files changed:** this entry and two earlier work-log entries; the merge brought in the README, recall and drift-log changes.

**Where it stands:** done. The limit is on `main` at plugin 0.15.15, and nothing is pushed.
