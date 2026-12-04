# failures/02: a timing question for command rules

**Their words:**
Commit, then start 02

**What I did:**
- I committed `failures/01-capture` as `b198c14` and created `failures/02-propose-and-recall` from it.
- The Stop sweep:
  - `hooks/stop.py` is now the one Stop handler.
  - It takes the capture flag and the turn's failure records, and blocks once with both reasons joined.
  - It asks only about failures that had a successful command after them.
  - `texts.failure_sweep` lists each failure with its exit code, its last output lines (a new setting, `failures.sweep_output_lines`) and what worked after it. It asks Claude to judge whether one was a fix worth keeping, and if so to propose a `tooling` or `gotcha` entry with `source = "failure"` and a `command_regex` trigger.
  - The Stop part of `capture.py` moved there.
- Command rules:
  - `match.for_command` matches a `command_regex` against the whole command and against each command in a chain (`cd src && dotnet build`).
  - PreToolUse on Bash shows matching rules once per session, through the same "not yet shown" path as file rules, now shared.
  - `mem` commands still only clear the capture flag.
- The existing gates pass: 461 passed, 1 skipped. I haven't written the new tests yet.
- While writing the skill guidance I found a timing problem: PreToolUse context can't stop the call that is already about to run.
  - A rule like "plain `dotnet build` fails here, use `./build.sh`" would arrive with the failing command, not before it, so the first try still fails every session.
  - That misses this step's definition of done ("avoided next session").
  - I proposed giving command rules an index line at session start as well. I stopped to ask, because it changes the agreed digest rule.

**Files changed:**
- `solution/lib/nsit/hooks/stop.py` (new), `solution/lib/nsit/hooks/capture.py`, `solution/lib/nsit/hooks/events.py`, `solution/lib/nsit/hooks/pre_tool_use.py`, `solution/lib/nsit/core/match.py`, `solution/lib/nsit/core/texts.py`, `solution/lib/nsit/core/settings.py`
- `.worklog/2026-12-04T184314Z-failures-02-timing-question.md` (this entry)

**Where it stands:**
Blocked: waiting for them to choose how a command rule reaches Claude before the command runs. Not committed.
