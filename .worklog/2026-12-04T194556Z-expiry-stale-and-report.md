# expiry/02-stale-and-report

**Their words:**
Yes, start 02

**What I did:**
- I created the branch `expiry/02-stale-and-report` from `expiry/01-predicates`.
- SessionStart now gathers the expiry facts once.
  - Expired entries are left out of the digest. Claude gets a notice naming the rule, why it ended, and to propose removing it (`mem forget` only on the person's yes).
  - Their keys go in the session file (`session.EXPIRED`), and `common.load` skips them, so PreToolUse stops bringing them up without re-running git. SessionStart itself loads them, to decide again.
  - I split `handle` into `_notices` (for Claude) and `_messages` (for the person), to stay under the complexity limit.
- Stale:
  - `core/expiry.py` now also lists path globs and content patterns, and `stale()` flags an anchor, glob or content pattern that matches no tracked file. Stale is reported, not removed.
  - `io/expiry_facts.py` uses one `git ls-files` for globs, and a scan of tracked files for content patterns, capped by a new setting, `stale.max_files_scanned`. Past the cap a pattern is unknown, not stale.
- The contract tests found that a freshly created `redesign` branch, with no commits yet, counted as merged, which ended "leave it until the redesign is merged" at once.
  - "Merged" now means the tip reached the main line through a merge commit, off its first-parent line.
  - Fast-forward and squash merges aren't detected, so such a rule stays active.
  - I renamed the setting `git.merge_commits_scanned` to `git.history_scanned`.
- Texts: `expired` and `stale` notices.
- Tests:
  - I added 10 tests in `tests/test_expiry_report.py` and 2 in `tests/test_expiry.py` (a fresh branch isn't merged; a fast-forward merge isn't detected).
  - In `test_session_start.py`, two tests now track a migration file, because their `migrations/**` rule was correctly flagged as stale.
  - I fixed a bug in my own test helper that re-created an existing branch.
- Skill: `branch_merged` needs a merge commit, and a new "Expired and stale rules" section says what to do with each notice.
- Docs: design notes (expiry as built), the architecture example, and a drift-log entry covering both expiry steps.
- I ran the gates: 525 passed, 1 skipped on 3.15; 526 passed on 3.8.
- I ran the scenario headless with haiku on a fresh fixture, which already has an unmerged `redesign` branch:
  - Session 1: "leave CataloguePage.cs alone until the redesign branch is merged…" got a proposed `constraint` (`**/CataloguePage.cs`, `branch_merged = "redesign"`), recorded after "Yes."
  - I merged `redesign` with a merge commit.
  - Session 2: asked to add a doc comment to `CataloguePage`, Claude said the rule no longer applies and asked before removing it. On "Yes, remove it." it ran `mem forget`. Its edit to the page was refused only because the scenario didn't allow the Edit tool.

**Files changed:**
- `solution/lib/nsit/core/expiry.py`, `solution/lib/nsit/io/expiry_facts.py`, `solution/lib/nsit/io/git.py`, `solution/lib/nsit/io/session.py`, `solution/lib/nsit/core/settings.py`, `solution/lib/nsit/core/texts.py`, `solution/lib/nsit/hooks/common.py`, `solution/lib/nsit/hooks/session_start.py`
- `solution/skills/mem/SKILL.md`
- `tests/test_expiry_report.py` (new), `tests/test_expiry.py`, `tests/test_session_start.py`
- `docs/design-notes.md`, `docs/architecture.md`, `docs/drift-log.md`
- `.worklog/2026-12-04T194556Z-expiry-stale-and-report.md` (this entry)

**Where it stands:**
Done, not committed.
