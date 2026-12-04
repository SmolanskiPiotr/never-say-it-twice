# Is a full budget refused silently?

**Their words:**
Budget: if that file already holds its limit of rules (10 principles, for example), the add is refused until one is merged or retired. - silently? Or with a warning?

**What I did:**
- I printed the real message from `core/texts.py`. A full kind is not silent: `mem add` exits with code 1 and writes to stderr "never-say-it-twice: refused, principles.toml is full (10 of 10). Nothing was written. Merge the new rule into an existing one (`mem replace`), or retire one (`mem forget <id>`) first. The budget is in .memory/settings.toml." Claude reads that and has to tell the person. The test `test_a_full_kind_is_refused` covers it.
- I pointed out a gap: there is no early warning before a kind fills up, and the person only hears about it through Claude. The `mem` skill (`recall/04`) will tell Claude to relay every refusal, and `/mem status` will show counts against budgets.
- I offered a cheap addition: after each successful add, show how full the kind is once it passes 80%, e.g. "principles.toml now holds 9 of 10". The 80% would be a setting.
- I changed no code. The no-git question from the previous turn is still open too.

**Files changed:**
- `.worklog/2026-12-04T153538Z-budget-not-silent.md` (this entry)

**Where it stands:**
Waiting for them: whether to add the near-full notice, and the open no-git decision. `store/06` is not committed.
