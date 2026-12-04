# Preparing the expiry merge

**Their words:**
Continue merge prep

**What I did:**
- I raised the plugin version to 0.5.0 and committed it as `1204da1`, together with the previous reply's work-log entry.
- Rules checklist:
  - `claude plugin validate` passes, with the same warnings as before.
  - `pip-audit` is clean, and `vendor/` matches `scripts/vendor.sh`.
  - The CLAUDE.md work-log block is unchanged.
  - No commits from before kick-off, and no network code.
- I ran `./check`: All good. Gates: 526 passed, 1 skipped on 3.15; 527 passed on 3.8.
- README:
  - I made line 12 say a branch counts as merged only through a merge commit, and committed it as `94a2dcc`.
  - The `/mem` status and doctor rows still describe planned features; I noted that in the merge message as a hand-in item.
- I tried the plugin headless with haiku and the `./try-plugin` settings on a fresh fixture with `redesign` merged, an expired constraint, a stale Seed gotcha and a live migrations rule. Asked to add a column:
  - Claude added a new `0003` migration.
  - It reported the expired rule and asked before removing it.
  - It didn't mention the stale rule, because the notice tells it to raise those when working near them.
- I drafted the merge message in my scratchpad folder.

**Files changed:**
- `solution/.claude-plugin/plugin.json` (committed in `1204da1`), `README.md` (committed in `94a2dcc`)
- `.worklog/2026-12-04T201628Z-expiry-merge-prep.md` (this entry)

**Where it stands:**
Ready to merge. Waiting for them to say "Merge it".
