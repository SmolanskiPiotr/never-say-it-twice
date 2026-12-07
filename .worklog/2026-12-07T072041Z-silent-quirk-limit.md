# Document the silent-quirk limit

**Their words:**

> Document the limit

**What I did:**
- I checked the notices about files changed on disk. The tree was clean on `main`; they came from my own branch switches and merges.
- While looking for where to write the limit, I found that the README already offers `gotchas.sweep = "long_turns"` / `"all_turns"`, which also ask on turns without a failure. Every trial and the benchmark ran at the default `failures`, so I wrote the limit as "at the default level" and said the higher levels aren't measured.
- On `docs/silent-quirk-limit` I added "Quirks that cause no failure" to the README. It has the catch table from `docs/recall.md`, the "remember that" way round the limit, and the unmeasured higher levels.
- In `docs/recall.md` I recorded their decision and the sweep level used. I added a drift-log entry, and `./check` has no FAIL.
- I committed `ea53525`.

**Files changed:** `README.md`, `docs/recall.md`, `docs/drift-log.md`, this entry.

**Where it stands:** committed on `docs/silent-quirk-limit`, not merged, nothing pushed.
