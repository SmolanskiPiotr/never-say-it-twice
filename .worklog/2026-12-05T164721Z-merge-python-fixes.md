# Merged the Python trial fixes into main (0.13.0)

**Their words:**

> all fixed on the subsession. Consolidate to main and prep for the next trial

**What I did:**
- **Review.** I read the uncommitted fixes the Python trial session left in this checkout:
  - the `committed_only` scope flag, so a block on `migrations/**` can still let new migrations through;
  - patterns that name `NAME=` are matched only against commands as written;
  - two capture keywords dropped;
  - new failure-sweep wording;
  - a skill line on answering "rules for X" from `mem list`;
  - 14 tests.
- **One fix of mine.** The skill's new paragraph sat in the middle of the subcommand bullet list. I moved it below the list.
- **Commit.** I committed it all on `trials/07-python-fixes` with the trial write-up and raised the version to 0.13.0, for the new schema field.
- **Pre-merge checks:**
  - the gates pass: 747 tests on Python 3.15 and 748 on 3.8;
  - `./check` has no FAIL, pip-audit is clean and vendor/ is unchanged;
  - the maintenance markers are unchanged at 16 and there are no complexity findings;
  - the haiku scenario pass ($0.25): B, C and E pass everywhere and D was caught on both stacks.
  - Python A missed again, in the same scripted turn-order pattern as on 0.12.1, which ran before these changes. I noted a watch item: the new sweep wording ("your own wrong use of a tool") could make Claude dismiss such quirks.
- **Merge.** I recorded the pass, updated the handover, and merged into `main`. I prepared the Node trial as a card ("mdsite", a markdown static-site generator with a light starting store, focused on learning).

**Files changed:**
- `solution/lib/nsit/core/match.py`, `model.py`, `settings.py`, `texts.py`, `tomlwrite.py`, `validate.py`;
- `solution/lib/nsit/hooks/bash_writes.py`, `common.py`, `pre_tool_use.py`;
- `solution/lib/nsit/io/git.py`, `solution/lib/nsit/read_commands.py`;
- `solution/skills/mem/SKILL.md`, `solution/.claude-plugin/plugin.json`;
- `tests/test_bash_writes.py`, `test_match.py`, `test_model.py`, `test_tomlwrite.py`;
- `docs/design-notes.md`, `docs/drift-log.md`, `docs/trials/python-medium.md`, `docs/scenario-results.md`, `docs/handover.md`.

**Where it stands:** merged into `main` as 0.13.0, not pushed. The Node trial is ready to start.
