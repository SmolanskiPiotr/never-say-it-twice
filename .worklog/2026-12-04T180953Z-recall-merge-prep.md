# Preparing the recall merge

**Their words:**
Continue merge prep

**What I did:**
- I raised the plugin version to 0.3.0 and committed it as `21fa92b`, the same way as at the store merge. That commit also took in the previous reply's work-log entry, which I didn't mention in its message.
- Rules checklist:
  - `claude plugin validate` passes. Its warnings (no author, licence or icon) are already on the follow-ups list.
  - `pip-audit` is clean, and `vendor/` matches `scripts/vendor.sh`; the only difference was an untracked, git-ignored `__pycache__`.
  - The CLAUDE.md work-log block is the same as in the kit.
  - No commit on the branch is from before kick-off.
  - The plugin has no network code.
- I ran `./check`: All good.
- I tried the plugin on a fresh fixture with the `./try-plugin` settings (haiku), with a UTC principle and an append-only rule for `migrations/**`. I asked for a new column and, in passing, for every migration to start with a comment line. Claude:
  - added a new `0003` migration rather than editing an old one;
  - gave it the comment line;
  - proposed the new rule as a convention scoped to `migrations/**`, waiting for a yes.
- I drafted the merge message, with the rules check, the drift-log entry, the plugin try, the gates and the maintenance result. It is saved in my scratchpad folder for the merge.

**Files changed:**
- `solution/.claude-plugin/plugin.json` (committed in `21fa92b`)
- `.worklog/2026-12-04T180953Z-recall-merge-prep.md` (this entry)

**Where it stands:**
Ready to merge. Waiting for them to say "Merge it".
