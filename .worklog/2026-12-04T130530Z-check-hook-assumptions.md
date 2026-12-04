# Check the design's Claude Code assumptions against the docs

**Their words:**
Yes, start step 2

**What I did:**
- I sent two helper agents to read the Claude Code docs: one for the hooks reference and guide, one for the plugin, skills and install pages. They told me which pages they read, and that some long sections were read only as summaries.
- I compared their reports with the design notes and wrote `docs/claude-code-facts.md`: the hook events, inputs and outputs we use, exit codes, matchers, timeouts, plugin layout, path variables, and command and skill naming. It ends with what this changes in the design and three things to try in a real session.
- The main findings: SessionEnd and PreCompact can't reach Claude or show the user a message, so the wrap-up sweep needs to move to Stop. PostToolUseFailure exists and carries the failed command and its exit code. Hooks run in parallel, so the write lock is needed. Commands should be written as skills. `bin/` is on Claude's Bash PATH.
- I proposed keeping local state under XDG rather than `CLAUDE_PLUGIN_DATA`, because the latter isn't visible to commands Claude runs.
- I marked step 2 as done in `docs/handover.md`, with a link to the new file.
- I did not change `docs/design-notes.md`: the design changes wait for their agreement.

**Files changed:**
- `docs/claude-code-facts.md` (new)
- `docs/handover.md`
- `.worklog/2026-12-04T130530Z-check-hook-assumptions.md` (this entry)

**Where it stands:**
Waiting for them: to agree the proposed design changes (the sweep at Stop, keeping XDG state) and to try three behaviours in a real session. Nothing is committed.
