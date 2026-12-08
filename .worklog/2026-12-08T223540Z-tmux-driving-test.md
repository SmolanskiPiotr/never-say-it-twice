# tmux driving test

**Their words:**
Yes, try tmux

**What I did:**
- I started Claude Code in a detached tmux session named `unitly`, the way `./try-plugin` does, on `~/demo/unitly-agent-test` with Sonnet. No trust prompt came up, and auto mode was already on.
- I wrote a helper in my scratchpad (`drive/say`). It types a prompt into the pane with `tmux send-keys`, presses Enter, waits until the turn is over, and prints the screen. It stops early if a permission or trust prompt appears, so a person can answer it.
- I ran Act 1 of the demo script. `/mem init` ran as a real slash command and made `.memory/`. The two-principles prompt gave two proposed principles, and after my "Yes." both were written to `.memory/principles.toml`. `/principles` listed them with why, said by and date.
- What I noticed:
  - The plugin's Stop-hook nudge shows in the TUI as "Stop hook reported a problem".
  - The rules are said by the git name "ElRuchaterro".
  - Claude Code shows a greyed-out suggested next prompt in the input box.
- For narration, the only text-to-speech tools installed are espeak-ng and spd-say.

**Files changed:** this work-log entry only. Outside the repo: `~/demo/unitly-agent-test/.memory/` and `CLAUDE.md`, made by the demo session.

**Where it stands:** the tmux route works for Act 1. The tmux session is still running for the person to look at. Waiting for them to decide on a full run and on narration.
