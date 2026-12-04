# Prepare the bootstrap merge to main

**Their words:**
Commit and prepare merge

**What I did:**
- I committed `bootstrap/05-readme` (`846ab80`).
- Before the merge, I ran the steps `CLAUDE.md` lists:
  - **Rules checklist:** I went through every item. Hard rules:
    - no secrets are stored;
    - the code is plain, and the vendored source is readable;
    - there are no network or model calls at run time;
    - the fixture is our own code;
    - our commits start on 4 Dec at 13:25 CET, after kick-off;
    - the scripts use only portable tools;
    - there are no merge or rewrite commits;
    - the CLAUDE.md work-log block is unchanged since the starter kit.
    The plugin item: it validates and works under the `./try-plugin` settings. The version is raised, `pip-audit` is clean, and `vendor/` matches the script's output. The video and the public repo are not done yet; they're hand-in items.
  - **Drift log:** one entry for this feature: mypy targets 3.10, so the 3.8 test run is mandatory. I ran it: 14 passed.
  - **Plugin try:** on a fresh fixture repo with the `./try-plugin` settings, headless with haiku, Claude ran bare `mem --version` and got `never-say-it-twice 0.1.0`, so `bin/` is on the PATH. My first attempt failed because the prompt came after `--allowedTools`; the second worked.
  - **Maintenance pass:** vulture reported only `EXIT_REFUSED`, which is kept on purpose because `mem add` uses it in `store/06`. pylint found no duplicate code. There is one justified `noqa` in `bin/mem`. ruff found nothing too complex.
- I raised `version` in `solution/.claude-plugin/plugin.json` from 0.1.0 to 0.1.1.
- Results after the bump: all gates pass on 3.15 and 3.8, and `./check` says "All good".
- I committed the version bump with this entry, and drafted the merge commit message for them to approve. I did not merge.

**Files changed:**
- `solution/.claude-plugin/plugin.json` (version)
- `.worklog/2026-12-04T142115Z-prepare-bootstrap-merge.md` (this entry)

**Where it stands:**
Waiting for their go-ahead to merge `bootstrap/05-readme` into `main` with `--no-ff`. Then they push.
