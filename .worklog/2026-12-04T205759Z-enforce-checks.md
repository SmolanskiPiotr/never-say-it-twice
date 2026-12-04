# enforce/02-checks

**Their words:**
Yes, start 02

**What I did:**
- I created the branch `enforce/02-checks` from `enforce/01-block`.
- Validation: `check` must now be a Python script inside `.memory/checks/`, so the trust list covers exactly what runs.
- `io/trust.py` (new): `trust.json` in the local state folder maps each script to the sha256 that was approved. `state_of` gives trusted, new, changed or missing.
- `trust_command.py` (new), `mem trust`:
  - With no argument, it lists the checks in use and their state.
  - With a script, it approves that script's current content.
  - `command_for` gives the person the full command (`python3 <plugin>/bin/mem trust <script>`).
- `hooks/checks.py` (new): after Edit, Write or MultiEdit, trusted checks matching the file run as `python3 <script> <file>` from the repo root, with a timeout.
  - A failure goes to Claude (`decision: block` with the end of the output, secret-filtered) and counts as broken.
  - New, changed or missing scripts are skipped, and the person is told once per session.
  - A timeout is reported but not counted as a failure.
- `events.py`: one PostToolUse dispatcher (Bash goes to failure recording; edits go to checks).
- Guards in PreToolUse: Claude's `mem trust <script>` is refused, and so is any file write into the state folder. Listing (`mem trust`) and Reads are allowed.
- SessionStart tells the person which checks wait for approval, with the commands.
- PostToolUse: hook timeout 5 s → 30 s in `hooks.json`; internal deadline 800 ms → 25 s; check timeout 20 s.
- I replaced a `str.removeprefix` (3.9+) with a 3.8-safe form.
- Tests:
  - I added 17 in `tests/test_checks.py` and 6 more check-path cases in `tests/test_model.py`.
  - Two old fixtures with a shell-command `check` now use a `.memory/checks/` script, or put the secret in another field.
- Skill: "Rules that need a check script" (say so plainly, write the script, give the link, never run `mem trust`, fix the code not the check). Docs: architecture row and a drift-log entry.
- I ran the gates: 555 passed, 1 skipped on 3.15; 556 passed on 3.8.
- I ran the scenario headless with haiku on fresh fixtures, with a `no-todo-in-src` check rule and its script approved as the person would:
  - Asked to add a method with a TODO: the rule came up when Claude read the file, so it never wrote the TODO and asked about an issue instead. The check had nothing to catch.
  - Asked to create a new file with a TODO, without reading first: the check ran after the write and its failure reached Claude, which named the rule and asked how to proceed.
  - My first try at the second run had a broken shell command (two here-documents on one line), so nothing ran and its output was the previous run's log. I reran it from a script file.

**Files changed:**
- `solution/lib/nsit/io/trust.py` (new), `solution/lib/nsit/trust_command.py` (new), `solution/lib/nsit/hooks/checks.py` (new), `solution/lib/nsit/hooks/events.py`, `solution/lib/nsit/hooks/enforce.py`, `solution/lib/nsit/hooks/pre_tool_use.py`, `solution/lib/nsit/hooks/session_start.py`, `solution/lib/nsit/core/validate.py`, `solution/lib/nsit/core/texts.py`, `solution/lib/nsit/core/settings.py`, `solution/lib/nsit/io/session.py`, `solution/lib/nsit/cli.py`, `solution/hooks/hooks.json`
- `solution/skills/mem/SKILL.md`
- `tests/test_checks.py` (new), `tests/test_model.py`, `tests/test_tomlwrite.py`, `tests/test_session_start.py`
- `docs/architecture.md`, `docs/drift-log.md`
- `.worklog/2026-12-04T205759Z-enforce-checks.md` (this entry)

**Where it stands:**
Done, not committed. After the commit, both enforce steps are ready for the merge prep.
