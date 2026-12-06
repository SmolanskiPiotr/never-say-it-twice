# Write the sieve into the trial rules; suggest a faster protocol

**Their words:**

> Yes, write it in

> is there a faster protocol you can suggest?

**What I did:**
- On a new branch `process/trial-sieve` I wrote `docs/trial-protocol.md`. It holds the loop's rules (until now only in chat and the session briefs), the sieve with its four classes, and a catch table for every write-up.
- I linked it from the handover, added a drift-log entry, and committed `a164eb1`.
- Then I answered their second question by suggesting a faster protocol in three tiers: a shape table in the tests, aimed scenarios on the existing fixture runner, and a recall benchmark on the 16 trial projects already built. A full trial would run only once, before hand-in. I built none of it.

**Files changed:** `docs/trial-protocol.md` (new), `docs/handover.md`, `docs/drift-log.md`, this entry.

**Where it stands:** the protocol is committed on `process/trial-sieve`, not merged. The faster protocol is waiting for their choice.
