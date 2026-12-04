# failures/02-propose-and-recall

**Their words:**
Index at start

**What I did:**
- `core/select.py`: command rules (entries with a `command_regex` trigger) now get an index line at session start that names the pattern. The index header now says "tasks and commands".
- `solution/skills/mem/SKILL.md`:
  - A command trigger is now described as listed at session start and matched within a chain.
  - A new "Learning from a failure" section: judge the later commands; `tooling` or `gotcha`; `source = "failure"`; a regex that matches the failing form, not the fix.
  - The whole-repository example no longer says "how it is built", which now belongs to tooling rules.
- Tests:
  - I added 17 tests to `tests/test_failures.py`:
    - the Stop sweep: swept once, a failure nothing fixed is dropped, the loop guard, one sweep with capture, output lines from settings;
    - command rules: before the command, within chains, once per session, other commands left alone, in the session-start index;
    - `command_parts`.
  - I updated `tests/test_session_start.py`: command rules are now indexed.
  - My first test entry used a bare `[trigger]` header inside the rule file, which the file format doesn't allow. `mem status` named the problem, and I switched to the inline form `mem` writes.
- Docs:
  - `design-notes.md`: what SessionStart loads, and why command rules are indexed.
  - `architecture.md`: the PreToolUse and Stop rows.
  - `drift-log.md`: a `failures/02-propose-and-recall` entry.
- I ran the gates: 478 passed, 1 skipped on 3.15; 479 passed on 3.8.
- I ran the scenario headless with haiku on fresh fixtures.
  - First run, with the prompt "Run dotnet build to check…": Claude ran `dotnet build 2>&1 | tail -n 40`. The pipeline's exit code was `tail`'s, so Claude Code saw a success and no failure was recorded. "Yes, record it." then got a proposal but nothing written, so session 2 had no rule.
  - Second run:
    - Session 1 asked for exactly `dotnet build`. It failed, Claude used `./build.sh`, and at the end of the turn it proposed a `tooling` entry with `source = "failure"` and `^dotnet build\s*$`. After "Yes." it recorded it.
    - Session 2, asked "Run dotnet build to check that the project compiles.": Claude ran `mem show build-with-build-sh` from the index, never ran plain `dotnet build`, and built with `./build.sh`.
- Earlier in this step, before their answer: the one Stop handler, `match.for_command`, command rules in PreToolUse, and the `failure_sweep` text (see the previous entry).

**Files changed:**
- `solution/lib/nsit/core/select.py`, `solution/lib/nsit/core/match.py`, `solution/lib/nsit/core/texts.py`, `solution/lib/nsit/core/settings.py`, `solution/lib/nsit/hooks/stop.py` (new), `solution/lib/nsit/hooks/capture.py`, `solution/lib/nsit/hooks/events.py`, `solution/lib/nsit/hooks/pre_tool_use.py`
- `solution/skills/mem/SKILL.md`
- `tests/test_failures.py`, `tests/test_session_start.py`
- `docs/design-notes.md`, `docs/architecture.md`, `docs/drift-log.md`
- `.worklog/2026-12-04T184906Z-failures-propose-and-recall.md` (this entry)

**Where it stands:**
Done, not committed. Follow-up: a failure hidden by a pipe (`cmd | tail`) is never recorded, because Claude Code reports the pipeline's exit code.
