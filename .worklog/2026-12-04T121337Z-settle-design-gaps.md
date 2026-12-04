**Their words:**

> Settle the gaps

**What I did:**

- I drafted a concrete resolution for each of the eight open gaps and replaced the "Not yet settled" list in `docs/design-notes.md` with them, marked as proposed and pending their OK:
  1. Secrets: one write gate that refuses secret-looking content, plus filtered failure output and a `doctor` scan.
  2. Kinds: six kinds, one file each, with a validator rule per kind; Checkpoint becomes local session state; `polarity` dropped.
  3. Schema: required and optional fields.
  4. Keeping it lean: budgets, a duplicate check on every add, a token limit at session start.
  5. Local state: kept outside the repo in the XDG state folder, so a committed trust list can't sneak in.
  6. Commands: one `/mem` command backed by a `bin/mem` CLI.
  7. Learning from failures: a failed command paired with the one that then worked, proposed at Stop, raised to a block after repeats.
  8. Dev environment: Ubuntu 24.04 in WSL, their step.
- I flagged the change from my earlier "git-ignored folder in the repo" idea for local state, and why.

**Files changed:** `docs/design-notes.md`, `.worklog/2026-12-04T121337Z-settle-design-gaps.md` (this entry)

**Where it stands:** waiting for them to accept or change the proposed resolutions.
