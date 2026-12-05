# Merged the rerun's capture fixes into main (0.12.1)

**Their words:**

> bugs fixed in subsession. Consolidate to main and let's move to the next trial

**What I did:**
- **Review.** I read the uncommitted fixes the rerun session left in this checkout:
  - the keyword nudge now skips a leading slash-command name, so `/never-say-it-twice:…` no longer triggers it;
  - only `mem add`, `replace` and `forget` clear the capture flag, not a read-only `mem show`;
  - 8 tests and a drift-log entry.
- **Commit.** I put them on `trials/06-capture-fixes` with the rerun write-up, raised the version to 0.12.1, and committed.
- **Pre-merge checks:**
  - the gates pass: 734 tests on Python 3.15 and 735 on 3.8;
  - `./check` has no FAIL (the one WARN was these uncommitted work-log entries);
  - pip-audit is clean and vendor/ is unchanged;
  - the maintenance markers are unchanged at 16 and there are no complexity findings;
  - the haiku scenario pass ($0.25): B passes on every stack, and C and E propose nothing. Python A missed for the known scripted turn-order reason (it proposed in session 2, after the scripted yes), not because of this change.
- **Merge.** I recorded the pass in `docs/scenario-results.md`, updated the handover, and merged into `main`. Then I started the Python trial session.

**Files changed:** `solution/lib/nsit/hooks/capture.py`, `solution/lib/nsit/hooks/pre_tool_use.py`, `solution/.claude-plugin/plugin.json`, `tests/test_capture.py`, `docs/drift-log.md`, `docs/trials/java-heavy-rerun.md`, `docs/scenario-results.md`, `docs/handover.md`.

**Where it stands:** merged into `main` as 0.12.1, not pushed. The Python trial is running in its own session.
