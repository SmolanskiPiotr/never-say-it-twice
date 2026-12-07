**Their words:**

Merge it anyway

**What I did:**

- I ran five haiku fixture scenarios on `handin/03-leftover-block` ($0.05). node-A, node-H, py-C and py-H passed; py-A was the known turn-order miss.
- I added a drift-log entry (merged on the person's call, against my recommendation, with the probe result), a context-size row and a handover update. I also reworded the README's Uninstall step, which said the leftover block sends Claude to a missing `mem`.
- `./check` and `scripts/dev-check` pass (1037 passed, 1 skipped). Then I merged into `main` as 0.15.18 with the checks in the merge message. Nothing pushed.

**Files changed:** `README.md`, `docs/drift-log.md`, `docs/context-size.md`, `docs/handover.md` (plus the branch's `solution/` and test changes, now merged)

**Where it stands:** done; merged into `main` (0.15.18), not pushed.
