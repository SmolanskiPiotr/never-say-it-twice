# expiry/01-predicates

**Their words:**
Yes, start expiry

**What I did:**
- I created the branch `expiry/01-predicates` from `main`.
- `core/expiry.py` (pure):
  - `needs(entries)` lists only what the facts must cover: branches, anchors (both `anchor_gone` and the entries' own `anchors`) and file checks.
  - `verdict(entry, facts)` returns active, expired or unknown. Unknown is never treated as expired.
  - `named_in_merge` recognises a branch named in a merge commit subject, without matching longer names.
- `io/git.py`: `yes_no` for git's yes/no commands, `main_line` (origin's default branch, else `main`, else `master`), `branch_ref` (local, else `origin/`), `is_ancestor`, `merge_subjects`, and `tracked_texts_found`.
  - `tracked_texts_found` finds anchors with one `git grep` that skips `.memory/`.
  - Each anchor the batch grep doesn't report is confirmed with its own `git grep -q`. With several patterns, `-o` can report only one of two overlapping matches, and a false "gone" would expire a rule.
- `io/expiry_facts.py`: `gather` collects the facts once.
  - A branch counts as merged when its tip is an ancestor of the main line. A branch deleted after merging counts when a merge commit on the main line names it.
  - Files are read with the size cap, never outside the repo.
- New setting `git.merge_commits_scanned`.
- `tests/test_expiry.py`, 30 tests:
  - verdicts with faked facts, `needs`, and merge-subject cases;
  - real temp repos: merged vs not; deleted after merging; never here; deleted unmerged; a `master` main line; an anchor surviving a rename and going with its text; overlapping anchors; `.memory/` not keeping an anchor alive; `file_contains`; a path outside the repo; no git on PATH.
- The rename test showed that `anchor_gone` searches literal text, so the skill's example `CataloguePage.Render` (a symbol path) would expire at once in C#.
  - I changed the test and the mem skill's example to literal text (`void Render(`).
  - The skill now says to use text that appears literally in the code.
  - A second failure was my own test's `git rm` on a modified file, which needed `-f`.
- I ran the gates: 508 passed, 1 skipped on 3.15; 509 passed on 3.8.
- Limits I set and will report:
  - Squash merges aren't detected.
  - A branch with no commits of its own counts as merged.
  - A branch deleted without a merge commit naming it stays unknown.

**Files changed:**
- `solution/lib/nsit/core/expiry.py` (new), `solution/lib/nsit/io/expiry_facts.py` (new), `solution/lib/nsit/io/git.py`, `solution/lib/nsit/core/settings.py`
- `solution/skills/mem/SKILL.md`
- `tests/test_expiry.py` (new)
- `.worklog/2026-12-04T190400Z-expiry-predicates.md` (this entry)

**Where it stands:**
Done, not committed. Step 02 wires the facts into SessionStart: expired entries are left out and reported, and stale anchors are flagged. A possible addition there: `mem add` warns when an anchor isn't found anywhere.
