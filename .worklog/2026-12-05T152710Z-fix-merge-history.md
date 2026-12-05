# Java trial finished; fixed the merge-as-flip bug

**Their words:**

> let it finish, then fix the merge bug

**What I did:**
- **The trial.** The Java trial session reported that it had finished: 15 headless Sonnet sessions over 12 sittings, $1.99, written up in `docs/trials/java-heavy.md`. It found 5 bugs and 1 miss and changed nothing in `solution/`. I read its bug sections.
- **The fix.** On a new branch `trials/01-merge-history`, I fixed Bug 5, where a merge was filed as a change of mind:
  - `mem replace --merged-from <id>` writes the merged rule without filing the old text as rejected and without counting a flip;
  - it carries the absorbed rule's history over and removes the absorbed rule;
  - code in `core/history.merged`, `Store.replace`, `commands.py`, `cli.py` and `texts.py`;
  - the mem skill now says to use it for a merge, including when a kind is full.
- **Tests and replay.** I added 4 tests, and `scripts/dev-check` passes (697 tests). I replayed the trial's actual merge on a scratch clone of the trial repo with the real `mem`: 9 principles, no `rejected` or `flips`, and `mem doctor` clean.
- **Docs.** I added a line to `docs/design-notes.md`, marked Bug 5 fixed in the trial doc, and added a drift-log entry. I didn't raise the version.

**Files changed:** `solution/lib/nsit/cli.py`, `solution/lib/nsit/commands.py`, `solution/lib/nsit/core/history.py`, `solution/lib/nsit/core/texts.py`, `solution/lib/nsit/io/store.py`, `solution/skills/mem/SKILL.md`, `tests/test_history.py`, `docs/design-notes.md`, `docs/drift-log.md`, `docs/trials/java-heavy.md` (new, written by the trial session, with my Bug 5 note added).

**Where it stands:** done but not committed (I commit only when asked). Bugs 1–4 from the trial aren't fixed, and the Python trial hasn't started.
