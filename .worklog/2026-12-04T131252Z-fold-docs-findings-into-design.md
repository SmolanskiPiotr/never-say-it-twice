# Fold the docs findings into the design notes

**Their words:**
Yes, fold them in

**What I did:**
- I updated `docs/design-notes.md` with what the docs check found:
  - the wrap-up sweep moves from PreCompact/SessionEnd to Stop, guarded by `stop_hook_active`;
  - local state stays under XDG, with the reason `CLAUDE_PLUGIN_DATA` doesn't fit;
  - the commands are skills, `bin/mem` is on Claude's PATH, and hooks call it by its full path;
  - failure capture uses the `PostToolUseFailure` event and its fields;
  - the failure policy now names `systemMessage`, sends PreCompact and SessionEnd errors to the log for the next SessionStart to report, makes our own deadline fire before the hook timeout, and requires locked writes because hooks run in parallel.

**Files changed:**
- `docs/design-notes.md`
- `.worklog/2026-12-04T131252Z-fold-docs-findings-into-design.md` (this entry)

**Where it stands:**
Done. Nothing is committed. Three behaviours from `docs/claude-code-facts.md` still need trying in a real session. The next handover step is writing `docs/architecture.md`.
