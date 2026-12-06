# Trial tier 3: the recall benchmark

**Their words:**

> Start tier 3

**What I did:**
- I read the planted quirks of six trial projects (py7, py10, java8, java11, node3, node6). I checked by hand, without Claude, that each visible quirk fails at the project's seeded commit, and that the silent setups work.
- I wrote `scripts/recall/bench.py`: a catalogue of the six projects with a visible probe (three sessions) and a silent probe (two sessions) each, run four cells at a time on fresh clones and scored mechanically. It reuses the scenario scorer's transcript readers.
- I tried two cells on haiku ($0.03), then ran all eleven on Sonnet ($1.96).
- The first visible numbers (recorded 2/6) came from my benchmark's prompts, not the plugin. I read every miss, fixed four benchmark mistakes, and reran the six visible cells on Sonnet ($1.86). The mistakes:
  - no "why?" in the prompt;
  - replaced entries not counted;
  - *followed* counted only commands, and once a `cat test.sh`;
  - py7's pattern matched the file name from the task.
- Results:
  - visible: noticed 6/6, recorded 5/6 (the sixth correctly held for a new yes after a length refusal), followed 6/6;
  - silent: noticed 2/5, recorded 0/5.
- I wrote `docs/recall.md`, added tier 3 to the trial protocol, added a drift-log entry, and committed `30cf4e7` on `test/recall-bench`. I had first written the script on `main` without a branch; I moved it to the branch before any commit.

**Files changed:** `scripts/recall/bench.py` (new), `docs/recall.md` (new), `docs/trial-protocol.md`, `docs/drift-log.md`, this entry.

**Where it stands:** committed on `test/recall-bench`, not merged, nothing pushed. Whether to build a way to catch silent quirks is their decision.
