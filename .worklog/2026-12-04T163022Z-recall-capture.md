# recall/05-capture

**Their words:**
Yes, start 05

**What I did:**
- I created the branch `recall/05-capture` from `recall/04-skills`.
- `core/match.py`: `capture_words()` finds the keywords from settings as whole words, ignoring case and treating a typographic apostrophe as a plain one.
- `io/session.py`: `put` and `take` (a locked read-and-remove), and the `capture` session key.
- `hooks/capture.py`:
  - **UserPromptSubmit:** on a keyword hit, Claude gets a one-line nudge to propose the rule with the mem skill, and the turn is flagged with only the matched keywords, never the person's words.
  - **Stop:** a flagged turn is swept once with `decision: block` and a reason asking whether a rule was stated. It answers nothing when `stop_hook_active` is set, and taking the flag makes it once per turn.
  - Any `mem` command in a Bash call clears the flag; PreToolUse on Bash calls `capture.mem_ran`.
- `core/texts.py`: the nudge and sweep texts.
- I added `tests/test_capture.py` with 19 tests:
  - keyword matching cases;
  - the nudge, and no nudge on an ordinary message;
  - keywords taken from settings;
  - the message never stored;
  - swept once at Stop, the loop guard respected, an unflagged turn not swept;
  - `mem` clearing the flag in several command forms, while other commands don't;
  - sessions kept separate.
- All gates pass: 437 passed and 1 skipped on 3.15, 438 passed on 3.8.
- The scenario, headless with haiku, on fresh fixtures:
  - Session 1, turn 1: asked to add `GET /authors` while mentioning "we use minimal API endpoints, not MVC controllers, because the team finds them simpler to review". Claude did the task and proposed a `decision` entry, with MVC controllers as the rejected option, waiting for a yes.
  - Turn 2 (`--continue`, "Yes, record it."): it was recorded in `decisions.toml` with the person's words as the source, scoped to `src/**`.
  - Session 2, asked directly "what did we decide…" without reading files: Claude didn't know. Because the decision was scoped to `src/**`, it isn't in the session-start digest by design; path rules come back only when a matching file is touched.
  - A second new session, asked to add `GET /publishers`: the rule came up on `Program.cs`, and Claude followed it and named it.
- I proposed a small design change so that agreed decisions are always answerable: decisions always get an index line in the digest, whatever their scope, and the digest header points to `mem list` for questions about earlier agreements. I didn't make the change, because it departs from the agreed rule that path-scoped entries never load at session start.

**Files changed:**
- `solution/lib/nsit/core/match.py`, `solution/lib/nsit/io/session.py`, `solution/lib/nsit/hooks/capture.py` (new), `solution/lib/nsit/hooks/events.py`, `solution/lib/nsit/hooks/pre_tool_use.py`, `solution/lib/nsit/core/texts.py`
- `tests/test_capture.py` (new)
- `.worklog/2026-12-04T163022Z-recall-capture.md` (this entry)

**Where it stands:**
Waiting for them to decide whether decisions should always appear in the digest index. Not committed.
