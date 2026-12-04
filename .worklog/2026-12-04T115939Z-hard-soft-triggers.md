**Their words:**

> so two stages basically. Hard trigger on file name, soft trigger on semantics

**What I did:**

- I confirmed their summary and refined it. The hard trigger is better keyed on what tools touch (paths in Read/Edit/Write, commands, errors, expiry conditions) than on names in the prompt. The soft trigger splits into retrieval (Claude pulls from a compact index by task) and capture (a keyword filter, with a wrap-up sweep as the safety net).
- I added a "Trigger model (draft)" section to `docs/design-notes.md`.

**Files changed:** `docs/design-notes.md`, `.worklog/2026-12-04T115939Z-hard-soft-triggers.md` (this entry)

**Where it stands:** brainstorming — waiting for their next topic.
