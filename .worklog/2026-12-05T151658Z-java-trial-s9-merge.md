# Java trial: sitting 9 merged two principles

**Their words:** none since the last entry. This reply follows notes from the side session.

**What I did:** I read the diff of `.memory/principles.toml` after sitting 9, ran `mem doctor` (clean), and read `solution/lib/nsit/core/history.py`. Ben chose to merge, and Claude did it with `mem replace`:
- `never-return-null` now also holds the requireNonNull rule;
- `require-non-null-arguments` was retired;
- `public-types-have-javadoc` was added as the 10th principle.

That is the budget working as designed. I found one candidate bug for triage. A merge, which widens a rule, is stored as a change of mind:
- the old text goes into `rejected` and `flips` goes up to 1 (`history.py:27-36`, `superseded`);
- the old text is still part of the rule, so the history now says something false about it ("rejected: never return null");
- the retired id leaves no trace anywhere.

**Files changed:** this entry only.

**Where it stands:** not finished. The Java trial is on sitting 10.
