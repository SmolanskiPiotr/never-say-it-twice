# Prepare the store merge to main

**Their words:**
Commit and prepare merge

**What I did:**
- I committed `store/07-mem-read-init` (`0520c10`).
- Before the merge, I ran the steps `CLAUDE.md` lists:
  - **Rules checklist:** I went through every item.
    - The secret gate protects every `mem` write, and there are still no network or model calls.
    - `mem init` touches only its own blocks in CLAUDE.md and `.gitattributes`.
    - The scripts use `fcntl` and `os.replace`, which work on macOS and Linux.
    - History is not rewritten, and the CLAUDE.md work-log block is untouched.
    - The video and the public repo are still hand-in items.
  - **Drift log:** the one store entry is `store/04-secrets`. Its impact on `store/06` (the `--secret-reviewed` flag) is done; its impact on `recall/04` (the skill wording) is still to come.
  - **Plugin try:** on a fresh fixture repo with the `./try-plugin` settings, headless with haiku, Claude ran `mem init`, `mem add`, `mem status` and `mem list --full`. Everything worked, and the files are correct.
  - **Finding from the try:** Claude Code's Bash safety check refused the first heredoc because it held an inline table with a quote ("expansion obfuscation"). Claude resent it with a `[trigger]` table header and it was accepted. I recorded this in `docs/claude-code-facts.md`: the `mem` skill (`recall/04`) must tell Claude to use table headers.
  - **Maintenance pass:**
    - vulture flags only enum members and settings that later steps use;
    - pylint finds no duplicate code, and ruff finds nothing too complex;
    - there are 2 justified `noqa` comments, one in `bin/mem` and one in the secret tests.
    - The test files each define their own `repo` fixture and `mem()` helper. I left that as a follow-up rather than a refactor step.
- I raised the plugin version from 0.1.1 to 0.2.0.
- Results:
  - `pip-audit` is clean, and `vendor/` matches what the script produces;
  - all gates pass: 346 passed and 1 skipped on 3.15, 347 passed on 3.8;
  - `./check` says "All good", and `claude plugin validate` passes.
- I drafted the merge commit message. I did not merge.

**Files changed:**
- `solution/.claude-plugin/plugin.json` (version), `docs/claude-code-facts.md`
- `.worklog/2026-12-04T154945Z-prepare-store-merge.md` (this entry)

**Where it stands:**
Waiting for them: the version bump and this entry aren't committed yet, and the `--no-ff` merge into `main` needs their go-ahead.
