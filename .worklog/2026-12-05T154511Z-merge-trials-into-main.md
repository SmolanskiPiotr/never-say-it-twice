# Merged the Java trial fixes into main (0.12.0)

**Their words:**

> Yes, merge

**What I did:** I ran the pre-merge checks from `CLAUDE.md` on the `trials/01`–`05` stack:
- **Rules checklist:** it found that step 05 hashed commands that might hold a secret, which a guess could recover. Fixed: commands the secret scanner flags are left out, with a test, committed on `trials/05`. Everything else on the checklist was yes.
- **Gates and `./check`:** the dev checks pass on Python 3.15 (727 tests) and 3.8 (728). `./check` shows all PASS. `pip-audit` found no known vulnerabilities, and `vendor/` is unchanged.
- **Fixture try:** I ran the haiku scenario pass ($0.26, 240 turns). A, B, C and E pass on every stack, there were no hook errors, and no regressions.
- **Maintenance:** no new TODO, HACK, noqa or broad-except markers (16 before, 16 after) and no complexity findings. The one pylint duplicate (`session.py`/`stats.py`) was already there.
- **Docs and version:** I raised the version to 0.12.0, recorded the pass in `docs/scenario-results.md`, added a new handover status and a drift-log note, then merged `trials/05-requested-breaks` into `main` with `--no-ff`.

**Files changed:**
- `solution/.claude-plugin/plugin.json`, `solution/lib/nsit/core/match.py`, `solution/lib/nsit/hooks/capture.py`;
- `tests/test_match.py`, `tests/test_enforce.py`;
- `docs/scenario-results.md`, `docs/handover.md`, `docs/drift-log.md`;
- the merge commit on `main`.

**Where it stands:** done. Merged into `main` and not pushed (the person pushes). The Python trial is next.
