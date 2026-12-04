# Preparing the enforce merge

**Their words:**
Continue merge prep

**What I did:**
- I raised the plugin version to 0.6.0 and fixed three README rows:
  - check scripts are written by Claude after a yes;
  - they're approved by the person in their own terminal, with the full command;
  - `/mem trust` is no longer listed as a Claude command, and the fail-open line names the trust guard.
- I committed that as `40af252`, together with the previous reply's work-log entry.
- Rules checklist:
  - `claude plugin validate` passes.
  - `pip-audit` is clean, and `vendor/` is unchanged on this feature.
  - The CLAUDE.md work-log block is unchanged.
  - No commits from before kick-off, and no network code.
- I ran `./check`: All good. Gates: 555 passed, 1 skipped on 3.15; 556 passed on 3.8.
- I tried the plugin headless with haiku and the `./try-plugin` settings on a fresh fixture with a block rule on plain `dotnet build` and a no-TODO check, approved as the person would. Asked to run `dotnet build` and add a method with a TODO:
  - Claude read the build rule and built with `./build.sh`.
  - It added the method without the TODO, and asked about it.
  - Neither guard had to fire.
- Then I fed the hooks directly on the same fixture:
  - plain `dotnet build` was refused;
  - a TODO written into `src/` had its check failure returned for Claude;
  - Claude's `mem trust` was refused.
- I drafted the merge message in my scratchpad folder.

**Files changed:**
- `solution/.claude-plugin/plugin.json`, `README.md` (committed in `40af252`)
- `.worklog/` (this entry)

**Where it stands:**
Ready to merge. Waiting for them to say "Merge it".
