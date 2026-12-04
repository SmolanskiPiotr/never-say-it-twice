**Their words:**

> ok, so for more ephemeral rules you propose writing bespoke scripts that will enforce them?

**What I did:**

- I clarified: no. Ephemeral rules use a fixed set of built-in declarative predicates for triggering, blocking and expiry, with no new code. Bespoke check scripts are the exception: only for durable, structural rules that keep getting broken and that no existing tool covers.
- I gave the brace/billing/GodFunction examples on each side of the line, and recorded the rule in `docs/design-notes.md`.

**Files changed:** `docs/design-notes.md`, `.worklog/2026-12-04T120728Z-scripts-only-for-durable-rules.md` (this entry)

**Where it stands:** brainstorming — waiting for their next topic.
