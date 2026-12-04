# failures/01-capture: a pairing question before code

**Their words:**
Yes, start failures

**What I did:**
- I read the failures plan, design notes section 7, the architecture rows for PostToolUse, PostToolUseFailure and PreCompact, and the probe findings on the payloads.
- I created the branch `failures/01-capture` from `main`.
- I tested the planned pairing rule ("a later success of the same tool and subcommand") against the fixture's quirk. The rule pairs `dotnet build` with `dotnet build DemoApp.slnx`. It misses the fix the fixture's README points to, `./build.sh`, and the architecture's own example, `pytest` followed by `python -m pytest`.
- I proposed instead that the hooks record the facts and leave pairing to Claude:
  - The failed command, with its exit code and the filtered end of its error.
  - The successful Bash commands that follow it in the same turn, up to a limit from settings, all through the secret gate.
  - At Stop (step 02), Claude judges which command, if any, was the fix.
- I wrote no code.

**Files changed:**
- `.worklog/2026-12-04T181657Z-failures-pairing-question.md` (this entry)

**Where it stands:**
Blocked: waiting for them to choose how a failure is paired with its fix.
