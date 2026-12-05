# Flakes by fact, built

**Their words:**

> Yes, build it

**What I did:**
- On `wrapup/04-same-code-flakes`, I built the same-code flake signal properly:
  - the code fingerprint in `io/git.py`;
  - a failed-runs table in local state (`io/failed_runs.py`, damaged = reported whole);
  - `hooks/same_code.py`, wired into the failure hooks;
  - settings (`same_code`, `commands_watched`, `fingerprint_untracked_max`);
  - a skill line;
  - README, architecture and design notes;
  - 13 tests.
- The gates pass on 3.15 and 3.8 (663).
- A scenario pass on haiku: no false entries from real bugs, a flake entered, a blip faded, and one earned raise. Plan, drift log and this entry are updated.

**Files changed:** solution/lib/nsit/io/git.py, solution/lib/nsit/io/failed_runs.py (new), solution/lib/nsit/hooks/same_code.py (new), solution/lib/nsit/hooks/failures.py, solution/lib/nsit/hooks/suspects.py, solution/lib/nsit/core/suspicions.py, solution/lib/nsit/core/settings.py, solution/skills/mem/SKILL.md, tests/test_same_code.py (new), README.md, docs/architecture.md, docs/design-notes.md, docs/plan.md, docs/drift-log.md.

**Where it stands:** done and committed on wrapup/04, not merged, not pushed. Next is wrapup/05, the review.
