# gotchas/01: the gotcha definition

**Their words:**

> Yes, start 01

**What I did:**
- I made the branch `gotchas/01-definition` from `gotchas/00-plan`.
- I wrote the agreed definition (a non-obvious quirk of the environment with a lasting cause, biting every time or only sometimes) into four places: the `mem` skill (its description, the kind table, a new "Spotting a gotcha" section with the `#if DEBUG`, Godot and racing post-build examples, and a line in "Learning from a failure"), the session-start header, and the Stop failure-sweep text.
- I added tests for the skill wording, the sweep text and the header. The longer header broke the small-budget test, so I shortened the sentence.
- The gates pass on the system Python and 3.8 (585 passed).
- I ran three headless haiku sessions on fixture copies:
  - Try 1: my planted quirk wasn't real.
  - Try 2: Claude found a fixable bug and proposed no gotcha, which is fair.
  - Try 3: an unfixable synced build file. Claude worked round it and proposed a good path-scoped gotcha, but only when an unrelated failure woke the Stop sweep.
- I recorded this in the drift log. I didn't commit.

**Files changed:** solution/skills/mem/SKILL.md, solution/lib/nsit/core/select.py, solution/lib/nsit/core/texts.py, tests/test_skills.py, tests/test_failures.py, tests/test_session_start.py, docs/drift-log.md.

**Where it stands:** done but not committed. The DoD is only partly met: a gotcha with no failing command was proposed, but only because a failure woke the sweep. The open question is whether the sweep should also ask on turns that had no failure. That belongs with gotchas/03 and needs their call.
