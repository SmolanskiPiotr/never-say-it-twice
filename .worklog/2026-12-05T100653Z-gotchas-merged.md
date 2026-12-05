# gotchas merged into main (0.9.0)

**Their words:** (none since the last entry; same turn as "so with the ledger we are done today…")

**What I did:**
- I committed the author/licence/icon step (ac00cc3).
- I ran the merge prep:
  - the maintenance pass (counts unchanged from main; the older notes are in files this feature didn't touch);
  - the version raised to 0.9.0 (c2ef859);
  - pip-audit clean;
  - `./check` all good;
  - a plugin try on a fresh fixture at the default level.
- I merged `handin/02-author-licence` (which carries handin/01 and gotchas/00–02) into main with `--no-ff` (f806e16). The results are in the merge message.
- The plugin try showed the piped-command gap again: Claude ran `dotnet build 2>&1 | tail -15; echo "EXIT=${PIPESTATUS[0]}"`, the shell said success, and nothing was learned at the default level. It's the same on main, not a regression. It also matters for the ledger, which relies on seeing failures.

**Files changed:** solution/.claude-plugin/plugin.json (version), plus the merge.

**Where it stands:** gotchas are on main, not pushed. The ledger isn't started. Waiting for their call on piped failures, which the ledger depends on.
