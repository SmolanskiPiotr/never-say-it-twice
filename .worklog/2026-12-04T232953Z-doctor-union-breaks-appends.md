# tidy/02-doctor: building it, and union breaks appends too

**Their words:**
Do all three

**What I did:**
- Session start: a rule file that can't be read is now named, both to Claude and to the person: "none of its N rules are used", with a pointer to `mem doctor`. Before, it said "1 stored entries have errors".
- `mem forget <id>` now removes every copy of an id that a merge left twice, and says so.
- `io/git.py`: `merges_changing_both_sides` finds the latest two-parent merge where both sides changed a rule file. Also `unchanged_since` and `file_at`. There's a new setting, `doctor.merges_checked` (20).
- `doctor_command.py` (new), `mem doctor`, read-only, and each finding comes with the fix to propose. It reports:
  - unreadable files, with the merge that likely broke them and the commands to see each side's change; the fix is to put back one side with `git show <side>:<file> > <file>` and redo the agreed changes with `mem`;
  - rules a merge mixed, which still read but match neither side;
  - entry problems, duplicates and over-budget kinds;
  - the same id in two kinds;
  - unused or missing check scripts;
  - stale anchors, paths and patterns;
  - secret-looking lines in rule files and check scripts, never the value;
  - settings problems.
- On my scratch repo from the last reply, it named the broken file, the merge and both sides, as intended.
- Tests: I wrote `tests/test_doctor.py` with real git merges. Two failures came from my own test data (no `src/` folder, and two rule texts similar enough that `mem add` refused one), which I fixed.
- The test "two branches each add a rule" then failed for real. I reproduced it by hand: two appended rules share identical lines (`why`, `said_by`, `scope`…), so union interleaved them and the file broke. Union breaks even the case it was chosen for.
- I stopped to ask, because this reverses an agreed design decision (`merge=union` in `mem init`).

**Files changed:**
- `solution/lib/nsit/doctor_command.py` (new), `solution/lib/nsit/cli.py`, `solution/lib/nsit/commands.py`, `solution/lib/nsit/core/blocks.py`, `solution/lib/nsit/core/settings.py`, `solution/lib/nsit/core/texts.py`, `solution/lib/nsit/hooks/session_start.py`, `solution/lib/nsit/io/git.py`, `solution/lib/nsit/io/store.py`
- `tests/test_doctor.py` (new), `tests/test_store.py`
- `.worklog/` (this entry)

**Where it stands:**
Not finished; 3 doctor tests still fail, waiting on the union decision. Not committed.
