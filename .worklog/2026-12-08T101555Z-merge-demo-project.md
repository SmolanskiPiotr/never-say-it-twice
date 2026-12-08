# Merge the demo project branch

**Their words:**
Merge it

**What I did:**
- I ran the pre-merge steps from CLAUDE.md. `scripts/context-size` was unchanged, and I added a row for this branch. `./check` passes. The branch has no change to `solution/` and adds no TODO, HACK, noqa, type: ignore or broad except. There have been no `solution/` commits since the last merge, so no fixes are circling a problem.
- I merged `handin/04-demo-project` into `main` with `--no-ff` (2f19075). The rules-check result is in the merge message.

**Files changed:** docs/context-size.md; this work-log entry.

**Where it stands:** done. `main` holds the demo project and script and is 7 commits ahead of GitHub. Pushing and recording the video are the person's.
