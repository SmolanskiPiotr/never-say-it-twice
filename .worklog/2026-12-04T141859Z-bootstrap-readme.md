# bootstrap/05-readme

**Their words:**
Yes, start 05-readme

**What I did:**
- I created the branch `bootstrap/05-readme` from `bootstrap/04-fixture`.
- I replaced the challenge brief in `README.md` with our own README; the brief is already kept in `docs/hackathon-brief.md`. The new README covers:
  - an honest status line: early development, and what works today, which is only `mem --version`;
  - how the plugin works;
  - requirements and the install command for the current repo;
  - how to update;
  - the commands;
  - a table of what it writes, where, and who writes it;
  - safety and privacy: no network or model calls, the secret gate, no background processes, fail open loudly;
  - the repo layout and development commands.
- Results:
  - `./check` says "All good": every item passes with no FAIL or WARN;
  - all gates pass.

**Files changed:**
- `README.md`
- `.worklog/2026-12-04T141859Z-bootstrap-readme.md` (this entry)

**Where it stands:**
`bootstrap/05-readme` meets its definition of done. Not committed. After it comes the first merge to `main`, with the rules check, maintenance pass and plugin try that `CLAUDE.md` requires.
