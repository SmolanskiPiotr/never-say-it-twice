# Settle the three open points in the architecture

**Their words:**
all three as you recommended them

**What I did:**
- In `docs/architecture.md` I replaced "Open points" with "Decided points":
  - Claude writes the checkpoint with `mem checkpoint` at the Stop sweep.
  - A rule counts as "broken" when its check fails, or when its command is run again after the rule was already shown that session.
  - `mem init` adds `merge=union` for the six kind files, named one by one so `settings.toml` is left out, inside a marked block in `.gitattributes`. A duplicate id after a merge is flagged by SessionStart and `doctor`.
- I noted one side effect: two branches changing the same entry now produce a duplicate id instead of a git conflict.
- Rule collisions between people stay open.
- I updated the three matching lines in `docs/design-notes.md`.

**Files changed:**
- `docs/architecture.md`
- `docs/design-notes.md`
- `.worklog/2026-12-04T134314Z-settle-open-points.md` (this entry)

**Where it stands:**
Done: the architecture has no open points apart from rule collisions. Nothing is committed. The next handover step is planning the step branches.
