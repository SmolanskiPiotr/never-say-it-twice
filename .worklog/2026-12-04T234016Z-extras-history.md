# extras/02-history

**Their words:**
(none since the last entry; working headless as they asked before bed)

**What I did:**
- I created the branch `extras/02-history` from `extras/01-haiku`.
- `mem history <id> [--kind]`:
  - it finds the rule's lines in the file as the last commit has it and runs `git log -L` over them, newest first, at most `git.history_shown` (20) commits;
  - lines with a hard secret finding are withheld, with a note to treat the secret as leaked;
  - a rule not committed yet is refused, with a pointer to `mem list` and `mem doctor`.
- New helpers: `blocks.entry_lines` and `git.line_history`. The skill's `/mem history <id>` tells the story, not the diff.
- Tests: `tests/test_history_command.py` (4): follows the rule through changes and skips another rule's change; refuses an uncommitted rule; withholds a secret once committed by hand; line ranges skip comments.
- I ran the gates: 583 passed, 1 skipped on 3.15; 584 passed on 3.8.
- I tried it on the tidy/01 fixture after committing its replace: `/mem history csharp-indent` gave both changes in plain words, newest first, with the reasons and the flips.
- Drift-log entry for extras/01 and extras/02.

**Files changed:**
- `solution/lib/nsit/read_commands.py`, `solution/lib/nsit/cli.py`, `solution/lib/nsit/core/blocks.py`, `solution/lib/nsit/core/settings.py`, `solution/lib/nsit/core/texts.py`, `solution/lib/nsit/io/git.py`
- `solution/skills/mem/SKILL.md`, `docs/drift-log.md`
- `tests/test_history_command.py` (new)
- `.worklog/` (this entry)

**Where it stands:**
Done, and committed next. Then the extras merge prep.
