# Hand-in rules check

**Their words:**
ok, let's prepare for wrap up. Go through the rules again, see if we meet every requirement. Skip the video for now, we will make it a separate step

**What I did:**
- I went through every item in `docs/rules-checklist.md` against `docs/hackathon-brief.md` and the repo as it stands on `main` (plugin 0.15.18). I changed no code or docs.
- I ran `./check` (all PASS), `scripts/dev-check` (1037 passed, 1 skipped) and `scripts/dev-check --py38` (1038 passed), `pip-audit` on the vendored requirements (no known vulnerabilities) and `scripts/vendor.sh` (no diff in `solution/vendor/`).
- I checked that the CLAUDE.md work-log section matches the kit word for word, that the first own commit is after kick-off (4 Dec 13:25 CET), that `origin/main` is an ancestor of `main` and the reflog shows no rebase, amend or squash, that the repo is public, that the last `solution/` change raised the version, that nothing in `solution/` imports a network library, that no file is minified, and that `docs/context-size.md` has a 0.15.18 row.
- I ran five haiku fixture scenarios with the plugin (about $0.08): node-H, py-C, py-H pass; node-A and py-A miss the known way (in s2 Claude asked for a yes instead of writing the entry). node-A passed in the last two runs, so this is haiku variance on that known miss.
- Gaps found: `main` is 21 commits ahead of GitHub, so the scored branch and the one-command install still serve the older plugin until the person pushes; the install from GitHub was last tried on 7 Dec and is worth one retry after the push; the video is left for its own step. Nit: `docs/design-notes.md` still says `tomli_w` is vendored, but only `tomli` is.

**Files changed:** this work-log entry only.

**Where it stands:** done. Every checklist item is a yes on `main` apart from the push and the video, which are waiting for the person.
