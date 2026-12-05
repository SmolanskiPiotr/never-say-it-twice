**Their words:**

Fix all. Make notes where fix is not feasible without making the plugin pointless or where security hardening is just imprctical

**What I did:**

- All on `wrapup/05-review`.
- B (shell injection through a check path): `is_check_path` now allows only `[A-Za-z0-9._-]` in each part of the path, and `command_for` quotes both paths with `shlex.quote`. I added tests with the attack paths and checked that they fail without the fix.
- C (bypassing the trust guard):
  - `mem trust <script>` now asks for a typed `yes` on a terminal. I checked that Claude's Bash tool has none: stdin is not a tty, and `/dev/tty` can't be opened.
  - PreToolUse refuses any Bash command that names `trust.json`.
  - The tests approve through a fake terminal. New tests cover no terminal, any answer but `yes`, and the Bash guard.
- A (prompt injection): the session-start digest and the rule blocks shown before a call now say that rules are repo content with limits, and that Claude should tell the person about any rule asking it to leak, approve or change permissions. I added tests, and raised one budget test from 120 to 200 tokens because the header grew.
- D (secrets): changed the README wording only.
- I updated the README (trust, secrets, rules as repo content), the mem skill, docs/code-review.md (a security-audit section, with notes on what can't be fixed and why), the drift log, and the version (0.11.3).
- scripts/dev-check passes (689 tests), the Python 3.8 run passes (690), and ./check has no FAIL.
- Found while checking and not fixed: `mem show <id>` prints an entry the hooks hide for holding a hard-tier secret. It is noted as a follow-up.

**Files changed:** README.md, docs/code-review.md, docs/drift-log.md, solution/.claude-plugin/plugin.json, solution/skills/mem/SKILL.md, solution/lib/nsit/{cli.py, commands.py, trust_command.py, core/select.py, core/texts.py, core/validate.py, hooks/pre_tool_use.py}, tests/{test_checks.py, test_model.py, test_pre_tool_use.py, test_session_start.py}, plus this entry.

**Where it stands:** done, not committed, waiting for the person to say commit.
