# Handover

Where the work stands, for the next session (on the Fedora machine). Read this, then [design-notes.md](design-notes.md).

Working rules are in `CLAUDE.md` ("How to work here"). The hackathon rules are kept in [hackathon-brief.md](hackathon-brief.md) and condensed into [rules-checklist.md](rules-checklist.md); deviations from the plan go in [drift-log.md](drift-log.md).

## Status (2026-12-05, 16:45 UTC)

- **On `main`, plugin 0.10.0, nothing pushed** (the person pushes):
  - all planned features;
  - `gotchas` (the definition, the sweep levels);
  - the README, author, Apache-2.0 licence, and an icon drawn by Codex;
  - `suspicions` (a ledger of intermittent failures, and reading exit codes that commands hide).

  `./check` passes.
- **Settled today:**
  - The piped-command question: reading printed exit codes, the CLAUDE.md line, and the ledger ignoring pipes.
  - The R&D on commands that hide their exit code, written up in [rnd/masked-exit-codes.md](rnd/masked-exit-codes.md). The prototype branch `rnd/masked-exit-codes` is not for merge.
- **Deferred (the person, 2026-12-05):** the demo video and the project to record it on are not part of the development cycle. First the plugin is wrapped up and signed off by both of us; then packaging (making the repo public, the hand-in merge, the video).
- **Left for the person:** pushing.
- **Follow-ups (small):**
  - `state_dir_of` lives in `trust_command.py` but three commands use it;
  - the `blocked_notice` "rule mem trust" wording;
  - `Kind.from_file_name` is used only by tests;
  - `settings.stale.unshown_sessions` is unused;
  - shared test fixtures could move to `conftest.py`;
  - the marketplace has no description (a `claude plugin validate .` warning);
  - an opt-in setting to refuse commands that hide their exit code, if a team wants certainty (R&D: sees everything, but about +50% turns).
- Older status, kept for the record:

## Status (2026-12-05, 00:50 UTC)

- **All features are on `main`** (plugin 0.8.0): store, recall, failures, expiry, enforce, tidy, extras. `./check` passes. Nothing is pushed: the person pushes.
- **`handin/01-readme`** is committed but not merged. It has the refreshed README and plugin descriptions.
- **Waiting for the person:**
  1. **Piped commands hide failures.** In the final scenario, Claude ran `dotnet build 2>&1 | tail -n 40`. The pipe's exit code is `tail`'s (0), so no failure hook fired and the build quirk wasn't learned. Options:
     - (a) a skill/session-start line asking Claude not to pipe builds and tests into `tail` or `head`;
     - (b) in PostToolUse, treat a pipeline whose output has error-looking lines as a possible failure for the Stop sweep, where Claude judges, so there's some noise;
     - (c) leave it as a documented limit.
     Not `set -o pipefail`: `git log | head` would then fail on SIGPIPE.
  2. The demo video, and making the repo public.
  3. Merging `handin/01-readme`, and the final version raise.
- Older status, kept for the record:

## Status (2026-12-04, UTC)

- Brainstorming is **done**. Every agreed decision is in [design-notes.md](design-notes.md). Only "rule collisions between people" is deliberately left open.
- No plugin code yet. `solution/` holds only `plugin.json`. `./check` fails on purpose: the README is still the challenge brief and `solution/` is empty.
- Deadline: **9 Dec 2026, 09:00 CET**. `main` is scored as it stands then.

## Next steps, in order

1. **Set up the Fedora machine:** clone the repo, install Claude Code and sign in, and check that Python 3 is installed. For development only (the plugin itself needs nothing installed): `pytest`, `mypy`, `ruff`.
2. **Check our assumptions about Claude Code against the docs.** During brainstorming the design leaned on hook behaviour that was described from memory, not checked:
   - which hook events exist and what each receives (UserPromptSubmit, PreToolUse, PostToolUse, a failure event after a tool call, Stop, PreCompact, SessionStart, SessionEnd);
   - whether PreToolUse and UserPromptSubmit can add context, and how PreToolUse denies a call;
   - how a hook shows a message to the user (needed for "fail open, but loudly");
   - hook timeouts in a plugin's hook config, the plugin root path variable, and whether plugins get a data folder of their own;
   - how plugin commands and skills are named (`/principles`, `/gotchas`, `/mem`, `/mem-haiku`).

   Docs: https://code.claude.com/docs/en/hooks, …/plugins/overview, …/plugins/manifest-reference.

   **Done 2026-12-04:** results and their effect on the design are in [claude-code-facts.md](claude-code-facts.md). Three items there still need trying in a real session.
3. **Write `docs/architecture.md` before any code.** Components (pure core, hook and CLI adapters, prompt layer), data flow, and a failure-mode table: what breaks, how it's noticed, what the user sees. Known trouble spots: hook latency, `tomli_w` reformatting whole files (we need our own canonical writer), concurrent writes (lock plus atomic rename), and fail-open with a visible message.

   **Done 2026-12-04:** [architecture.md](architecture.md), reviewed and agreed.
4. **Drafted 2026-12-04:** [plan.md](plan.md), waiting for review. **Plan the steps:** stacked `<feature>/<NN>-<step>` branches, a `--no-ff` merge to `main` at the end of each feature. Get something worth scoring onto `main` early.
5. One of the first steps is **a small fixture project** (no client code) for scenario tests and the demo video.

## How the person works (preferences stated in the chat)

- Python, never Node. Strict typing (`mypy --strict`).
- Every timestamp stored in UTC, with `_utc` in its name.
- No magic numbers: limits go in `.memory/settings.toml`.
- No silent behaviour: say plainly when a rule needs a script, and link it; tell the user when the plugin fails; no background processes.
- No redacting: refuse the write instead.
- Brainstorm first, then plan, then code. Architecture is written down before development.
- Commit only when asked. No pull requests. Never rebase, squash or force-push.

## Still unclear

- **Deferred (2026-12-04):** doesn't affect current work; revisit before recording. The demo video: the hackathon page says to record it on "the kit's practice app", but the kit's README says "a project of your own", and the kit includes no app. Worth asking in the hackathon Slack.
