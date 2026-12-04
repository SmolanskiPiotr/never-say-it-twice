# recall/01-wrapper

**Their words:**
Yes, start recall

**What I did:**
- I created the branch `recall/01-wrapper` from `main`, which now has `store` merged.
- `io/session.py`: per-session state in `session-<id>.json` in the local state folder, with `update()` that returns False when an item was already recorded, and `errors.log`. Both are written under the state lock.
- `hooks/runner.py`, the wrapper behind `mem hook <event>`:
  1. it reads the JSON from stdin;
  2. it finds the repo from the payload's `cwd`. Without a repo or `.memory/` it answers `{}` at once;
  3. it loads settings and finds the state folder;
  4. it runs the event's handler under an internal deadline (SIGALRM from `deadlines.<event>_ms`) with stdout captured;
  5. it prints exactly one JSON object.
  On any failure it exits 0. It logs one line, passing the message through the secret scanner first, and shows a `systemMessage` once per kind of failure per session. Its `except BaseException` is the plugin's one broad except, marked with a noqa and a reason.
- `hooks/events.py`: the seven events, each with a do-nothing handler that answers `{}`. The later recall steps fill them in.
- `hooks/hooks.json`: all seven events use the exec form `python3 "${CLAUDE_PLUGIN_ROOT}/bin/mem" hook <event>`. The matchers come from the architecture, and every timeout is longer than its deadline. `claude plugin validate` lists all seven.
- `cli.py`: a `mem hook <event>` subcommand.
- `core/texts.py`: the hook-failed message.
- I added `tests/test_hook_wrapper.py` with 18 tests:
  - every event answers exactly one JSON object;
  - the early exits;
  - the context passed to the handler;
  - stray prints captured;
  - an exception exits 0 with a message and a log line;
  - once per kind per session, but every failure logged;
  - the deadline firing within 2 s;
  - bad input;
  - a secret in an exception never logged;
  - `bin/mem hook` as a subprocess, clean and under 1 s;
  - `hooks.json` covering every event, each with room for its deadline.
- One test had a typo, which I fixed.
- All gates pass: 364 passed and 1 skipped on 3.15, 365 passed on 3.8.
- I measured a hook with nothing to do on a set-up fixture at about 0.05–0.06 s.
- I ran a real headless Claude Code session (haiku) on a fresh fixture with the plugin loaded. The hooks ran, and no hook-failed notice appeared.

**Files changed:**
- `solution/lib/nsit/io/session.py`, `solution/lib/nsit/hooks/runner.py`, `solution/lib/nsit/hooks/events.py`, `solution/hooks/hooks.json` (new)
- `solution/lib/nsit/cli.py`, `solution/lib/nsit/core/texts.py`
- `tests/test_hook_wrapper.py` (new)
- `.worklog/2026-12-04T155600Z-recall-wrapper.md` (this entry)

**Where it stands:**
`recall/01-wrapper` meets its definition of done. Not committed: waiting for them.
