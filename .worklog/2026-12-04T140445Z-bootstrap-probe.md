# bootstrap/03-probe

**Their words:**
Yes, start 03-probe

**What I did:**
- I created the branch `bootstrap/03-probe` from `bootstrap/02-vendor`.
- I built a throwaway probe plugin in `tests/probe/`:
  - hooks that log Bash PreToolUse, PostToolUse and PostToolUseFailure payloads to the project folder and return a `systemMessage`;
  - a `mem` skill that echoes its arguments;
  - a README.
- `claude plugin validate` passes on the probe, with warnings.
- I ran it headless three times with `claude -p --model haiku`, with the same settings `./try-plugin` uses, on a scratch git repo in my scratchpad:
  1. `false`, `ls /nonexistent-probe-dir`, `echo probe-ok`: the two failures fired PostToolUseFailure, with `error` = `Exit code N` plus stderr; the success fired PostToolUse.
  2. The `systemMessage` came out as a user-facing `system/informational` event prefixed `<event>:<tool> says:`.
  3. `/mem doctor` and `/nsit-probe:mem status` both reached the skill, with their arguments.
- I recorded the answers in `docs/claude-code-facts.md`. All three are "yes", so the design doesn't change.
- I asked them to look once at how a `systemMessage` appears in the interactive terminal.
- Claude Code printed a warning that this sign-in ends between 9 and 12 Dec. I passed that on, because the deadline is 9 Dec, 08:00 UTC.
- All gates pass.

**Files changed:**
- `tests/probe/.claude-plugin/plugin.json`, `tests/probe/hooks/hooks.json`, `tests/probe/hooks/log.py`, `tests/probe/skills/mem/SKILL.md`, `tests/probe/README.md`
- `docs/claude-code-facts.md`
- `.worklog/2026-12-04T140445Z-bootstrap-probe.md` (this entry)

**Where it stands:**
`bootstrap/03-probe` meets its definition of done. An optional look at the interactive display is waiting for them. Not committed.
