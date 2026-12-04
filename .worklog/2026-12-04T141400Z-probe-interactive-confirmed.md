# Interactive probe run confirmed

**Their words:**
[pasted: screenshot of an interactive Claude Code session with the probe loaded: "run false with Bash" shows "Ran 1 shell command · 1 failed" with two dim lines under it, "PreToolUse:Bash says: PROBE systemMessage from PreToolUse" and "PostToolUseFailure:Bash says: PROBE systemMessage from PostToolUseFailure"; "/nsit-probe:mem Doctor" answered "PROBE-MEM-SKILL-OK args=[Doctor]"]

**What I did:**
- I read the screenshot. A `systemMessage` shows interactively as a dim, indented line under the tool call, without verbose mode. The namespaced skill works interactively, and arguments keep their case.
- I recorded both points in `docs/claude-code-facts.md`: our messages must be short and start with the plugin's name, and `mem` should match subcommands without regard to case.

**Files changed:**
- `docs/claude-code-facts.md`
- `.worklog/2026-12-04T141400Z-probe-interactive-confirmed.md` (this entry)

**Where it stands:**
`bootstrap/03-probe` is fully checked. Not committed: waiting for them.
