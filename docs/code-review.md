# Code review findings

Outside reviews of the plugin, what we found when we checked them, and what we did. Fixes are in [drift-log.md](drift-log.md) under the branch that made them.

## Codex, 2026-12-05 (main at 1d5306d), fixed on `wrapup/05-review`

| # | Finding | Verdict | What changed |
|---|---|---|---|
| 1 | Rules sharing an id across kinds can be suppressed or misattributed | real | `mem add` refuses an id another kind already uses. Session state (shown, indexed, broken) and `stats.json` name an entry `kind:id`, so two kinds left with one id by a merge stay two rules. |
| 2 | The trust guard misses `python3 <plugin>/bin/mem trust …` | **not real**, see below | none |
| 3 | Finding the repo can use up the hook's timeout before the internal deadline starts | real | The deadline covers finding the repo, starting with the event's default until the project's settings are read. |
| 4 | Different commands can share one same-code suspicion | real | The id is `same-code-<slug>-<8 hex of the command's sha256>`. |
| 5 | Past the untracked-file cap, changed code can look unchanged | real | Past `git.fingerprint_untracked_max`, the fingerprint is unknown (None) and nothing is compared. |
| 6 | A failed fingerprint consumes the pending failure | real | The fingerprint is taken first. If it is unknown, the failure stays for a later comparison. |
| 7 | A damaged same-code or ledger file is silent until the next session | real | The first time in a session a hook finds a damaged file, the person gets a `systemMessage`. SessionStart still reports it every time. |

### Why finding 2 is not real

The claim is that `TRUST_BY_CLAUDE` in `hooks/pre_tool_use.py` matches `mem trust …` but not the form the person is told to run, `python3 <plugin>/bin/mem trust <check>` (`trust_command.command_for`).

The pattern is `\bmem\b[^;&|\n]*\btrust\s+\S`. In `python3 /…/solution/bin/mem trust x`, the `/` before `mem` is a word boundary, so `\bmem\b` matches the `mem` at the end of the path, and ` trust x` follows. I checked it against the guard itself:

| Command | Refused |
|---|---|
| `python3 /home/…/solution/bin/mem trust .memory/checks/x.py` (the exact `command_for` output) | yes |
| `python3 ./bin/mem trust a` | yes |
| `"$CLAUDE_PLUGIN_ROOT/bin/mem" trust a` | yes |
| `cd solution && bin/mem   trust a` | yes |
| `MEM=bin/mem; $MEM trust a` | no |
| `python3 -m nsit.cli trust a` (with `PYTHONPATH` set by hand) | no |

So the documented form is caught. What gets through is indirection: a variable, an alias, a different entry point. No pattern over command text can close that, because the shell can always build the command at run time. The guard is there to stop Claude approving a check *by habit*, for example running the command the notice just showed. It is not a sandbox against a Claude that is trying to get around it. The real protection is that the trust list lives outside the repo (`$XDG_STATE_HOME`), where no clone or commit can pre-fill it, and that Claude is told that approving is the person's decision. Making the guard airtight would need an approval Claude can't produce at all, such as a prompt only a person's terminal can answer. That is out of scope for the hackathon and belongs in the follow-ups.
