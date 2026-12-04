# What if the project doesn't use git?

**Their words:**
user.name - what if the project is not configured for git? What if it uses a different source control or none at all?

**What I did:**
- I checked where the design leans on git. It finds the project root (`git rev-parse`), takes the person's name from `git config user.name`, and derives the local-state repo id from the git common dir. It also relies on git for history (`history <id>` with `git log -L`), for the `branch_merged` expiry, for `merge=union` in `.gitattributes`, and for "git keeps the history" when an entry is removed.
- As built in `store/06`, `mem` refuses outside a git repo, and refuses when `user.name` isn't set.
- I proposed degrading gracefully instead of requiring git:
  - the root is the git top level, else the nearest folder up with `.memory/`, else the folder Claude started in;
  - the name comes from `git config user.name`, else a name saved once in the person's own config (`~/.config/never-say-it-twice/config.toml`, set by `mem whoami --set`). There's no silent fallback to the login name: `mem` asks;
  - the repo id comes from the root's real path;
  - git-only features (`branch_merged`, `history`, `merge=union`) are switched off with a visible notice.
  - Other version-control systems count as "no git", except Jujutsu repos that share a `.git`, which work as git.
- I suggested doing it as its own small step after this one, so `store/06` stays as it is. I changed no code.

**Files changed:**
- `.worklog/2026-12-04T153514Z-no-git-question.md` (this entry)

**Where it stands:**
Waiting for them: support projects without git (as a separate step), or require git and say so in the README.
