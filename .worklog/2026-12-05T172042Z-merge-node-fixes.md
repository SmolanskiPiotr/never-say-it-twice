# Merged the Node trial and its fixes into main (0.13.1)

**Their words:** none since the last entry ("do it in a subsession. That subsession should fix all the surfaced bugs before returning control"). This turn followed the Node session's report and the scenario run.

**What I did:**
- **Report.** The Node trial session reported that it had finished its trial: 19 sessions plus a haiku, $1.93. It had learned 3 quirks and 2 rules, with the right scope shapes, including `committed_only`. It found 3 bugs and fixed them, uncommitted:
  - a fix whose output git ignores read as "passed unchanged" and raised false flake suspicions;
  - "tokens" in a file name was treated as a possible secret, so the fix was dropped from the sweep;
  - `strength = "note"` was used on a rule that matches only a wrong form.
- **Review.** I reviewed the diff. The secret-scanner change still catches passwords in commands and prose (spot-checked), and there's no import cycle.
- **Commit.** I committed it on `trials/08-node-fixes` with the version raised to 0.13.1.
- **Pre-merge checks:**
  - the gates pass: 769 tests on Python 3.15 and 770 on 3.8;
  - `./check` has no FAIL;
  - the maintenance markers are unchanged at 16, and the only duplicate is the existing `session.py`/`stats.py` one;
  - the haiku scenario pass ($0.25): B, C and E pass everywhere, D was caught on both stacks and Python F was caught.
- **The A misses.** I investigated them: Node and Rust are the scripted turn-order miss (no failure sweep in their session 1 in either pass, so the change can't be the cause). Godot is a scorer artifact: the rule was followed, with the import run first.
- **Merge.** I recorded the pass and the handover (all three trials done, open items listed) and merged into `main`.

**Files changed:**
- `solution/lib/nsit/core/failures.py`, `secrets.py`, `texts.py`;
- `solution/lib/nsit/hooks/bash_writes.py`, `common.py`, `pre_tool_use.py`, `same_code.py`;
- `solution/lib/nsit/io/git.py`;
- `solution/skills/mem/SKILL.md`, `solution/.claude-plugin/plugin.json`;
- `tests/test_failures.py`, `test_same_code.py`, `test_secrets.py`, `test_suspect_hooks.py`;
- `README.md`, `docs/architecture.md`, `docs/design-notes.md`, `docs/drift-log.md`, `docs/trials/node-light.md`, `docs/scenario-results.md`, `docs/handover.md`.

**Where it stands:** merged into `main` as 0.13.1, not pushed. All three stack trials are done.
