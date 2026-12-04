# Near-full budget notice; git required for now

**Their words:**
yes, add it. As to git - assume giit for now and let's plan a gitless change when the project is releasable

**What I did:**
- Near-full notice, added to `store/06-mem-write`:
  - a new setting, `budgets.near_full_percent` (default 80);
  - after a successful `mem add`, once the kind holds at least that share of its budget, `mem` prints for example "gotchas.toml now holds 4 of 5. Tell the person: when it is full, a new rule has to replace or retire an existing one." The text is in `core/texts.py`.
  - I added a test that fills a budget of 5: the notice appears from 4 of 5 on and says 5 of 5 at the end.
- Git:
  - The README requirements now say a git repository with `user.name` is needed, and that projects without git aren't supported yet.
  - `docs/design-notes.md` records the decision.
  - `docs/plan.md` has a new part 9, "After hand-in: gitless", with the fallback plan from the previous turn.
- I added the new settings (the near-full share, the git timeout, similarity) to the settings list in `docs/architecture.md`.
- All gates pass: 327 passed and 1 skipped on 3.15, 328 passed on 3.8.

**Files changed:**
- `solution/lib/nsit/core/settings.py`, `solution/lib/nsit/core/texts.py`, `solution/lib/nsit/commands.py`, `tests/test_cli_write.py`
- `README.md`, `docs/design-notes.md`, `docs/plan.md`, `docs/architecture.md`
- `.worklog/2026-12-04T154130Z-near-full-and-git-plan.md` (this entry)

**Where it stands:**
`store/06-mem-write` is done, including the notice. Not committed: waiting for them.
