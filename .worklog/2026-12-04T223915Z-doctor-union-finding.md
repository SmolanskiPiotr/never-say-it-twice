# tidy/02-doctor: what a union merge really does

**Their words:**
Yes, start 02

**What I did:**
- I created the branch `tidy/02-doctor` from `tidy/01-replace`.
- I read what's there already. `mem status` lists validation problems; `check_kind` finds duplicate ids within a kind and kinds over budget; expiry finds stale anchors, globs and patterns.
- Before writing the doctor, I tried the plan's test case for real in a scratch repo: `mem init`, two rules, the same rule replaced differently on two branches, both merged into `main` with the `merge=union` attribute that `mem init` sets.
- Result: git merged without a word. Union kept both sides' changed lines inside the one entry (two `text`, `why` and `said_by` lines), so `conventions.toml` is no longer valid TOML.
- Every rule in that file stops being used, including the one nobody touched. The session-start notice only says "1 stored entries have errors and are not used", which undersells it. The design expected a duplicate id instead.
- I stopped to ask how to handle it before building the doctor, because it changes how the store reads files.

**Files changed:**
- `.worklog/` (this entry)

**Where it stands:**
Waiting for them to choose how a union-merged entry is read and repaired.
