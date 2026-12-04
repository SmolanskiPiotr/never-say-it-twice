# failures/01-capture

**Their words:**
Claude judges

**What I did:**
- I had a web-fetch helper agent read the Claude Code hooks page for how PreCompact output is used. It reported:
  - exit-0 stdout becomes instructions for the compaction summary;
  - PreCompact's `systemMessage` and `continue` are discarded;
  - the page doesn't say whether JSON on stdout is parsed or taken as text.
  So I made the wrapper print plain text for PreCompact, or nothing.
- I recorded two real payloads with the probe plugin on the fixture, with `cwd` and `transcript_path` replaced: plain `dotnet build` failing with MSB1011, then `./build.sh` working. They are now `tests/payloads/`. Both carry the same `prompt_id`, which marks the turn.
- `core/failures.py` (pure): `parse_error` reads `Exit code N` and the output, and a `Recorder` (secret scanner plus limits) does the rest:
  - It makes a failure record: the command, the exit code, the last output lines and `when_utc`.
  - It drops any output line with a secret finding, hard or soft, and counts the lines withheld.
  - It drops the whole record if the command itself has a finding.
  - It notes the successful commands that run after a failure in the same turn.
- New settings under `[failures]`: `line_max_chars`, `command_max_chars`, `commands_after`, `max_pending`.
- `io/session.py`: a `FAILURES` key and `Session.change`, which edits a value under the lock.
- `hooks/failures.py`:
  - PostToolUseFailure records a failure, skipping interrupted calls and `mem` itself.
  - PostToolUse notes successful Bash commands, without writing when nothing has failed.
  - PreCompact gives a plain-text instruction naming the waiting failures.
- `hooks/runner.py`: PreCompact prints plain text, or nothing, even on failure; the failure is still logged.
- Tests:
  - I added `tests/test_failures.py` with 23 tests built on the recorded payloads.
  - In `test_hook_wrapper.py`, I split the "one JSON object" contract test from a new plain-text one for PreCompact.
- I ran the gates: 461 passed, 1 skipped on 3.15; 462 passed on 3.8.
- I ran a real headless session (haiku) on the fixture:
  - The session file held the `dotnet build` failure, with the MSB1011 line and `./build.sh` noted after it.
  - After `/compact`, the summary kept why it failed and what worked. That fits our PreCompact note, but such a short session doesn't prove the note was used.
  - My first try looked at the wrong state files and transcript folder; the rerun with correct lookups gave these results.
- Docs:
  - `design-notes.md` section 7: Claude judges; records go through the secret scanner; PreCompact prints plain text.
  - `architecture.md`: the PostToolUse and PreCompact rows, and the failure example.
  - `claude-code-facts.md`: `prompt_id`, and PreCompact with JSON being undocumented.
  - `drift-log.md`: a `failures/01-capture` entry.
  - `README.md`: the local-state row now says failed commands are kept there.

**Files changed:**
- `solution/lib/nsit/core/failures.py` (new), `solution/lib/nsit/hooks/failures.py` (new), `solution/lib/nsit/core/settings.py`, `solution/lib/nsit/core/texts.py`, `solution/lib/nsit/hooks/events.py`, `solution/lib/nsit/hooks/runner.py`, `solution/lib/nsit/io/session.py`
- `tests/test_failures.py` (new), `tests/payloads/bash-failure-dotnet-build.json` (new), `tests/payloads/bash-success-build-sh.json` (new), `tests/test_hook_wrapper.py`
- `docs/design-notes.md`, `docs/architecture.md`, `docs/claude-code-facts.md`, `docs/drift-log.md`, `README.md`
- `.worklog/2026-12-04T182435Z-failures-capture.md` (this entry)

**Where it stands:**
Done, not committed. Step 02 (the Stop sweep and `command_regex` recall) is next.
