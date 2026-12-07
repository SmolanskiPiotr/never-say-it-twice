# An Uninstall section in the README

**Their words:**

> Yes, add it

**What I did:**
- I made branch `docs/uninstall` and added an "Uninstall" section to `README.md` with four steps:
  - the two `claude plugin` commands;
  - deleting the `CLAUDE.md` marker block;
  - keeping or `git rm`-ing `.memory/`;
  - removing the XDG state folder.
- I tried the commands in the throwaway config from the last check. Uninstall had already worked there, and `claude plugin marketplace remove` cleared the last trace from Claude Code's config.
- I grepped `solution/` to back the line "nothing else is written". The only write outside the repo is the XDG state folder.
- I added a drift-log entry, ran `./check` (no FAIL; the WARN is the uncommitted work-log entries), and committed on the branch (29712e2). Not merged, not pushed.

**Files changed:** README.md, docs/drift-log.md, this entry.

**Where it stands:** done on the branch, waiting for the person's word to merge into `main`.
