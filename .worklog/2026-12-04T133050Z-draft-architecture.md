# Draft the architecture

**Their words:**
Yes, start it

**What I did:**
- I wrote a first draft of `docs/architecture.md` (handover step 3), based on the design notes and the facts in `docs/claude-code-facts.md`. It covers:
  - the guiding principles: Claude compiles and scripts execute; hooks never write the repo; one gate for every write; a pure core with thin adapters; fail open, loudly;
  - the file layout inside `solution/` and where local state lives;
  - each component: the pure core, the store (block-level edits, lock and atomic rename), local state, the hook adapters with an event table, the `mem` CLI with its write pipeline, and the prompt layer;
  - four data-flow examples;
  - a failure-mode table, notes on hook latency, the list of settings, and open points.
- New choices made in the draft, for the person to review:
  - hooks only report expired entries and never remove them;
  - there is no SessionEnd hook;
  - `mem` takes entries as TOML on stdin;
  - store writes edit only the changed `[[entry]]` block;
  - the repo id is derived from the git common dir.
- I marked step 3 as drafted in `docs/handover.md`.

**Files changed:**
- `docs/architecture.md` (new)
- `docs/handover.md`
- `.worklog/2026-12-04T133050Z-draft-architecture.md` (this entry)

**Where it stands:**
Waiting for them to review the draft and the three open points (who writes the checkpoint, what counts as a rule being "broken", and `merge=union`). Nothing is committed.
