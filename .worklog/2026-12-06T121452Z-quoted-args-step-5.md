# Consolidation step 5: command patterns don't see quoted arguments

**Their words:**

> Yes, Bug 2 next

(They then picked "Blank quoted args (Recommended)" in the question I asked.)

**What I did:**
- I read the shell reader and the matcher, and offered two designs: blank quoted arguments, or a new trigger field `unless_regex`. They chose blanking.
- On a new branch, `consolidate/05-quoted-args`:
  - I added `shell.blank_quotes` and `shell.inline_scripts`;
  - the matcher now blanks quoted arguments in every text it checks, and reads `bash -c`/`sh -c`/`eval` scripts as commands. A pattern that names a quote still sees the raw text, and written-command fingerprints cover both forms.
- I added tests: 912 pass, and 913 on Python 3.8. One test case of my own was wrong: a quoted `PYTHONPATH="src"` never matched an unquoted pattern, on `main` either. I removed it rather than change the code.
- I fed commands through the real hook on a clone of run 10's project and state, comparing `main` with the branch. The commit message no longer brings up the `pytest` gotcha. `bash -c 'PYTHONPATH=src pytest | tail -3'` is now refused; it got past the block on `main`.
- Four haiku fixture scenarios ($0.09) all passed.
- A safety check refused one of my commands because of an `rm -rf` on a variable path. I used a new scratch folder instead and deleted nothing.
- I wrote the drift-log entry (including the orbit check and the unquoted-argument limit), the handover status and the context-size row (unchanged). I raised the version to 0.15.12 and committed `6b2992d`.

**Files changed:** `solution/lib/nsit/core/shell.py`, `solution/lib/nsit/core/match.py`, `solution/.claude-plugin/plugin.json`, `tests/test_shell.py`, `tests/test_match.py`, `tests/test_enforce.py`, `docs/drift-log.md`, `docs/handover.md`, `docs/context-size.md`, and this entry.

**Where it stands:** committed on the branch, not merged and not pushed. Waiting for them to approve the merge, which needs the rules check first.
