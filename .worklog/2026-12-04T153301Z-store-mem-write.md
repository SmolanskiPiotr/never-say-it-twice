# store/06-mem-write

**Their words:**
Yes, start 06

**What I did:**
- I created the branch `store/06-mem-write` from `store/05-io`.
- `core/similar.py`: two entries are similar if they share an id, or if they apply in the same place (same scope paths, content regex, task, trigger, or both unscoped) and their texts share at least 2 meaningful words making up 60% or more of the shorter text. Both limits are a new `similar` settings section.
- `core/texts.py`: every message `mem` shows, in one place. None of them holds a value; each says what was or wasn't written and what to do next.
- `nsit/commands.py`:
  - `add`, `replace` and `forget`. The entry comes as TOML on stdin, either as key lines or one `[[entry]]` block.
  - The pipeline: read, then the two-tier secret gate (hard: refused; soft: stopped until `--secret-reviewed "<why>"`, which never lets a hard finding through), then refuse `recorded_by`/`when_utc` from Claude and stamp them from `git config user.name` and the clock, then validate, check similarity (refused unless `--different-because "<how>"`), check the budget, write, and print the block exactly as written.
  - `replace` finds the entry's kind by id, or takes `--kind` when the id is in two files. It skips the similar and budget checks, because replacing is the cleaning action.
  - A busy lock is a refusal, exit code 1.
- `cli.py`: the `add`, `replace` and `forget` subcommands. Commands and kinds are case-insensitive, per the probe. `main()` now takes its streams and cwd, so it can be tested in-process.
- I added `tests/test_cli_write.py` with 28 tests. They cover every refusal path: outside a repo, no git user, empty or bad stdin, two entries, provenance supplied by Claude, an invalid entry, hard secrets (also when reviewed), the soft prose password `adam111` (never echoed), a reviewed soft mention, similar and same-id-in-another-kind, a full budget, bad settings, busy, replace and forget. They also check that the printed block matches the file, and run a heredoc through `bin/mem`.
- All gates pass: 326 passed and 1 skipped on 3.15, 327 passed on 3.8.

**Files changed:**
- `solution/lib/nsit/commands.py`, `solution/lib/nsit/core/similar.py`, `solution/lib/nsit/core/texts.py` (new)
- `solution/lib/nsit/cli.py`, `solution/lib/nsit/core/settings.py`
- `tests/test_cli_write.py` (new)
- `.worklog/2026-12-04T153301Z-store-mem-write.md` (this entry)

**Where it stands:**
`store/06-mem-write` meets its definition of done. Not committed: waiting for them.
