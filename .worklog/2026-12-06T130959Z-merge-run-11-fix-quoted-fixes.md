# Merge loop run 11, then fix its quoted-fix regression

**Their words:**

> Merge, then fix

**What I did:**
- **Run 11 checks** on `trials/19-java-loop-11`:
  - `./check`: all good;
  - tests: 913 passed;
  - haiku fixtures ($0.07): py-B, node-B and node-C pass; py-A was the known turn-order miss.
  - The skill grew 1.0%, which has a reason.
- I added the context-size row and merged run 11 into `main` (`13c8705`, 0.15.13) with the check results in the message.
- **The fix:** on a new branch, `consolidate/06-quoted-fixes`, I made a command pattern match a view only if it matches both the text as written and the text with quoted arguments blanked. Quoted text can now take a match away but never add one.
- **Fix checks:**
  - tests: 920 pass, also on Python 3.8;
  - through the real hook on a clone of run 11's project and state: the quoted fix is quiet, a missing fix still shows the rule, and every block result is the same as on `main`;
  - haiku fixtures, with reruns ($0.17): py-C and node-B pass. node-A missed 2 of 3 on the branch and 2 of 2 on `main`, so it's the known turn-order noise, not this change.
- **My mistake:** my commit command had a broken Python heredoc, so the code commit (`a6e6015`) went in without its docs. I added them in a second commit (`7762509`) rather than amend, and said so in the drift log.

**Files changed:** `solution/lib/nsit/core/match.py`, `solution/.claude-plugin/plugin.json`, `tests/test_match.py`, `docs/drift-log.md`, `docs/handover.md`, `docs/context-size.md`, and this entry.

**Where it stands:** run 11 is merged. The fix is committed on `consolidate/06-quoted-fixes` (0.15.14), not merged. Nothing is pushed.
