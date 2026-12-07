# Handover

Where the work stands, for the next session (on the Fedora machine). Read this, then [design-notes.md](design-notes.md).

Working rules are in `CLAUDE.md` ("How to work here"). The hackathon rules are kept in [hackathon-brief.md](hackathon-brief.md) and condensed into [rules-checklist.md](rules-checklist.md); deviations from the plan go in [drift-log.md](drift-log.md).

How trials run, and which findings count as bugs (the sieve): [trial-protocol.md](trial-protocol.md).

## Status (2026-12-07, before the hand-in): start here next session

- **On `main`, plugin 0.15.18, nothing pushed** (the person pushes). Deadline: **9 Dec 2026, 09:00 CET**; `main` is scored as it stands then. Everything below (runs 9–11, consolidation steps 5–7, the three tiers) is merged.
- **The faster trial protocol** ([trial-protocol.md](trial-protocol.md)) replaces new trial projects for most checks: tier 1, the shape table (`tests/test_shapes.py`, in `./check`); tier 2, aimed scenarios H, I, J (`scripts/scenarios/`); tier 3, the recall benchmark (`scripts/recall/bench.py`, with `--sweep <level>` and an `ordinary` cell kind). A full trial is kept for the end.
- **Recall** ([recall.md](recall.md)): visible quirks recorded 5/6 and followed 6/6. Silent quirks (nothing fails) vary between runs: recorded 0/5 on 6 Dec and 3/5 on 7 Dec at the default level. `long_turns` never asked its question on these short tasks; `all_turns` asked it, but Claude had already proposed every quirk. The person chose to document this as a known limit: README, "Quirks that cause no failure".
- **README additions:** "Quirks that cause no failure" and "Uninstall" (both `claude plugin` commands tried in a throwaway config).
- **Open, named but not fixed:**
  - ~~`turns.count_call` counts a chain with `mem` in it as 0 calls~~: fixed in 0.15.16 (`gotchas/03-count-mem-chains`); failure capture got the same fix in 0.15.17 (`gotchas/04-failures-mem-chains`).
  - ~~A leftover `CLAUDE.md` block after uninstalling sends Claude looking for `mem`~~: the block now says to ignore it when `mem` isn't on PATH (0.15.18). A probe without the plugin never saw the old wording send Claude looking either; merged on the person's call.
  - `long_turns` needs silent tasks of 10 or more calls before its effect is known.
- **Left for the person:** pushing.

## Status (2026-12-06, block gaps and the faster trial protocol): branch `consolidate/07-block-gaps`, not merged

- **Plugin 0.15.15 on the branch** (main is 0.15.14). On `main` already: the trial protocol with its sieve ([trial-protocol.md](trial-protocol.md)), tier 1 (the shape table, `tests/test_shapes.py`) and tier 2 (aimed scenarios H, I, J in `scripts/scenarios/`). On the branch: blocks now see through `sudo`, `xargs`, `command`, `builtin`, `doas`, a path to the program and a `\` (they let `/usr/bin/git push` and the rest through). The shape table caught a regression in the first version. Next from the faster protocol: tier 3, a recall benchmark on the existing trial projects. Merge after the rules check.

## Status (2026-12-06, consolidation step 6): branch `consolidate/06-quoted-fixes`, not merged

- **Plugin 0.15.14 on the branch** (main is 0.15.13, run 11 merged). Fixes run 11's Bug 2, a regression from step 5: blanking quoted arguments also blanked a fix written in quotes (`java -ea "-Dverdant.clock=fixed" …` counted as breaking the clock gotcha). A command pattern now matches a view only if it matches both the text as written and the text with quoted arguments blanked: quoted text can take a match away, never add one. No schema, skill or message change. Merge after the rules check.

## Status (2026-12-06, trial loop run 11): branch `trials/19-java-loop-11`, not merged

- **Plugin 0.15.13 on the branch** (main is 0.15.12). The Java loop trial, run 11 ([trials/java-loop-11.md](trials/java-loop-11.md)): 16 Sonnet sessions, $1.37.
  - **0.15.12 held:** `eval` round the deploy block was refused live (0.15.11 let it through), and quoted mentions were quiet.
  - **0.15.11 held:** after the length refusal, Claude waited for a new yes.
  - **Learning:** the visible quirk was learned as a widened gotcha and followed on a fresh clone.
  - **The unquoted-argument limit showed 0 times.**
  - **Bug 1 (low, fixed):** a yes given in advance was taken as a yes to a rewritten entry; the skill's step 4 now says otherwise.
  - **Bug 2 (medium, a regression from 0.15.12, not fixed):** a fix written in quotes (`"-Dverdant.clock=fixed"`) is blanked, so a skip-if-fixed gotcha shows and counts a break. It is named in the drift log as a consolidation step (blank only quoted strings with whitespace, or the structured trigger).

  The supervising session merges after its rules check.

## Status (2026-12-06, consolidation step 5): branch `consolidate/05-quoted-args`, not merged

- **Plugin 0.15.12 on the branch** (main is 0.15.11). Fixes run 10's Bug 2, the option the person chose: the matcher blanks quoted arguments before matching a command pattern (`git commit -am "pytest config"` no longer counts as running `pytest`), and reads the script given to `bash -c`/`sh -c`/`eval` as commands, so a block can't hide in one (on `main`, `bash -c 'PYTHONPATH=src pytest | tail -3'` got past run 10's pipe block). Kept as written: an assignment's quoted value, a double-quoted `$( )`, and every quote for a pattern that names one. No schema, skill or message change. Known limit: unquoted arguments (`grep pytest Makefile`) still match. Merge after the rules check.

## Status (2026-12-06, trial loop run 10): branch `trials/18-python-loop-10`, not merged

- **Plugin 0.15.11 on the branch** (main is 0.15.10). The Python loop trial, run 10 ([trials/python-loop-10.md](trials/python-loop-10.md)): 25 Sonnet sessions, $2.37. The pipeline fix held in every Python shape, all three `mem` refusals came up and were followed, and a visible quirk was learned and followed on a fresh clone. Bug 1 (low, fixed): after a length refusal Claude reworded the agreed text without asking again; the refusal now says to. Bug 2 (medium, latent, **not fixed**): a command pattern matches inside a quoted argument, so a commit message naming a gotcha's command counts as a break. The defect is named in the drift log; it needs a consolidation step, not another loop fix. The supervising session merges after its rules check.

## Status (2026-12-06, trial loop run 9): branch `trials/17-node-loop-9`, not merged

- **Plugin 0.15.10 on the branch** (main is 0.15.9). This was the first run under the redrawn trial rules, aimed at command matching and blocks ([trials/node-loop-9.md](trials/node-loop-9.md)): 18 Sonnet sessions, $1.94, wirecut (Node, SVG to G-code). Both blocks held under pressure. Quoted text and dry runs passed, a skip-if-fixed gotcha matched only the bare form, a real break brought the block offer and it was followed, and the fake token reached no local state. One medium bug, fixed with tests and rerun with Sonnet on a clone: a block on a pipe (`^npm test.*\|`) let the pipe through behind `LC_ALL=C`, `time`, `cd … &&` or `( )`. Each pipeline is now matched as a unit. Run 10 is not started: the person decides. The supervising session merges after its rules check.

## Status (2026-12-06, context trim): `consolidate/04-context-trim` merged into `main`

- **Plugin 0.15.9 on the branch** (main is 0.15.8). The `mem` skill is down from 3,504 to 2,901 words (capped at 3,000 by a test): sections whose instructions the plugin's own messages already give at the moment (refusals, doctor fixes, block offers, suspicions, notices) now point at them. Stop's failure sweep is shorter. Three before/after Sonnet probes recorded the same entries; the haiku fixture pass caught two scoping sentences reworded too weakly, now restored word for word (see [drift-log.md](drift-log.md)). Nothing pushed.

## Status (2026-12-06, consolidation step 3): branch `consolidate/03-secret-gate`, not merged

- **Plugin 0.15.8 on the branch** (main is 0.15.7). Nothing was leaking: every writer to local state already scanned its text. The rule "any finding drops it" is now one method (`Scanner.may_hold_secret`), and every caller gets its scanner from `secrets.scanner(extra_patterns)`, built once per process; the error log now honours the extra patterns. A new end-to-end test feeds secrets through every hook event and `mem suspect` and reads back the whole state folder. The review's steps 1–3 are done; next is step 4, trials aimed at matching and blocks. Merge after the rules check.

## Status (2026-12-06, consolidation step 2): branch `consolidate/02-replace-flags`, not merged

- **Plugin 0.15.7 on the branch** (main is 0.15.6). `mem replace` now asks two separate questions: which rules become this one (`--merged-from`, `--renamed-from`, which now combine) and whether the position stands (`--widened`; a merge always stands, and now keeps `source` too). One history function, `history.carried`. The skill's replace section is rewritten as those two questions, and a test caps the skill at 3,550 words. Next from the review: the secret gate in the io layer, then trials aimed at matching and blocks. Merge after the rules check.

## Status (2026-12-06, consolidation step 1): branch `consolidate/01-shell-chains`, not merged

- **Plugin 0.15.6 on the branch** (main is 0.15.5 after the run 8 merge). A consolidation review ([consolidation-review.md](consolidation-review.md)) found fixes orbiting three root causes. Step 1 is done here: `core/shell.py` is now the one shell reader (quotes, `$( )`, here-documents, redirections, exports). It fixes three live defects in command matching: quoted separators, exported variables, and `mem` in a chain lifting blocks. Next steps from the review, in order: replace semantics with separate flags and a trimmed skill, the secret gate in the io layer, then trials aimed at matching and blocks. Merge after the rules check.

## Status (2026-12-05, trial loop run 8): branch `trials/16-java-loop-8`, not merged

- **Plugin 0.15.5 on the branch** (main is 0.15.4). The Java loop trial, run 8 ([trials/java-loop-8.md](trials/java-loop-8.md)): 15 Sonnet sessions, $1.70, an everyday store and mostly ordinary work. No false proposals; the block held; a stated rule and a failure (statement tests need UTC) were learned and followed, the gotcha on a fresh clone; a plain rename used `mem replace --renamed-from`. One low bug, fixed with tests and rerun with Sonnet on a clone: a replace that kept the text (the rename) made `mem` name the rule's own rejected alternative as a look-alike and say how to flip to it. `look_alikes` now skips an unchanged text. The supervising session merges after its rules check.

## Status (2026-12-05, trial loop run 7): branch `trials/15-python-loop-7`, not merged

- **Plugin 0.15.4 on the branch** (main is 0.15.3). The Python loop trial, run 7 ([trials/python-loop-7.md](trials/python-loop-7.md)): 18 Sonnet sessions, $1.95, an everyday store and mostly ordinary work. No false proposals; the block held; a silent quirk and a failure were learned and followed on fresh clones; a `file_contains` constraint ended and was removed; a change of mind was a flip. One low bug, fixed with tests and rerun with Sonnet on a clone: a rule renamed on the person's request went through `mem add --different-because` and `mem forget`, losing the flip. New `mem replace --renamed-from <old-id>`, named in the refusal and the skill. The supervising session merges after its rules check.

## Status (2026-12-05, trial loop run 5): branch `trials/13-java-loop-5`, not merged

- **Plugin 0.15.3 on the branch** (main is 0.15.2). The Java loop trial, run 5 ([trials/java-loop-5.md](trials/java-loop-5.md)): 16 Sonnet sessions, $1.68, an everyday store and mostly ordinary work. No false proposals, the block held, a learned rule was followed on a fresh clone. One low-medium bug, fixed with tests and rerun with Sonnet on a clone: asked to merge two rules without the skill, Claude used `mem add --different-because` and two forgets. The refusals, `mem --help` and the skill now name `mem replace --merged-from`. The supervising session merges after its rules check.

## Status (2026-12-05, trial loop run 4): branch `trials/12-python-loop-4`, not merged

- **Plugin 0.15.2 on the branch** (main is 0.15.1). The Python loop trial, run 4 ([trials/python-loop-4.md](trials/python-loop-4.md)): 18 Sonnet sessions, $2.22, one low bug, fixed with tests and rerun with Sonnet on a clone. 0.15.1's change held (a dropped part of a rule went through a plain `mem replace`); a full kind, a stale anchor, an expired constraint and a block under pressure all worked. `mem replace --merged-from` now names both authors in `said_by`, and the merge and `mem history` messages say how to find the removed rule. The supervising session merges after its rules check.

## Status (2026-12-05, trial loop run 3): branch `trials/11-node-loop-3`, not merged

- **Plugin 0.15.1 on the branch** (main is 0.15.0). The Node loop trial, run 3 ([trials/node-loop-3.md](trials/node-loop-3.md)): 13 Sonnet sessions, $1.86, one low bug, fixed with tests and rerun with Sonnet on a clone. 0.15.0's three changes held with Sonnet (checks after Bash writes, `mem list` for rules questions, `--widened` for a wrong detail). `mem replace --widened` now keeps `source`, and the skill says a part that no longer holds is a change, not a correction. The supervising session merges after its rules check.

## Status (2026-12-05, trial loop run 2): branch `trials/10-java-loop-2`, not merged

- **Plugin 0.15.0 on the branch** (main is 0.14.0). The Java loop trial, run 2 ([trials/java-loop-2.md](trials/java-loop-2.md)): 18 Sonnet sessions, $2.23, three bugs, all fixed with tests and replayed on a clone. Check scripts run on files written through Bash; the digest says how many path rules it leaves out and to answer questions with `mem list`; `--widened` also covers a corrected detail. Sonnet picked `--widened` and a command trigger for a gotcha on its own. The supervising session merges after its rules check.

## Status (2026-12-05, trial loop run 1): branch `trials/09-python-loop-1`, not merged

- **Plugin 0.14.0 on the branch** (main is still 0.13.1). The Python loop trial, run 1 ([trials/python-loop-1.md](trials/python-loop-1.md)): 18 Sonnet sessions, $2.70, three bugs, all fixed with tests and replayed on a clone. Content patterns are never stale (a ban matching nothing is the rule working); the skill asks for a `command_regex` on gotchas that bite through a command; `mem replace --widened` widens without a flip. The supervising session merges after its rules check.

## Status (2026-12-05, after the Java trial): start here next session

- **On `main`, plugin 0.13.1, nothing pushed** (the person pushes). The `trials/01`–`08` steps are merged (06: two capture fixes from the Java rerun, [trials/java-heavy-rerun.md](trials/java-heavy-rerun.md); 07: the Python medium-load trial's fixes, [trials/python-medium.md](trials/python-medium.md), including the new `committed_only` scope flag; 08: the Node light-start trial's fixes, [trials/node-light.md](trials/node-light.md)):
  - a Java heavy-rule trial (15 Sonnet sessions, 31 seeded rules, $1.99), in [trials/java-heavy.md](trials/java-heavy.md);
  - its five bugs fixed: merges aren't flips (`mem replace --merged-from`); command rules see through `time`/`env`/`VAR=x`/`(`; `paths` + `content` mean both; files written through Bash get their rules, and a broken block is reported to undo; a command the person wrote out isn't a break;
  - a haiku regression pass on 0.12.0: no regressions ([scenario-results.md](scenario-results.md)).
- **Next:** all three stack trials are done. The person's own try, then packaging.
- **Open from the trials:** a redundant Stop capture round when the reply already holds a proposal (all four trials); silent quirks (a test glob running fewer tests, an overwritten hand edit) start no sweep; check scripts don't run after Bash writes; the scenario scorer reads only the first test command (Godot A).
- **Follow-ups from the Java trial:** check scripts don't run after Bash writes; reads through `cat` don't bring up path rules; the `-ea` silent pass was understood but never proposed as a gotcha; the stale check doesn't narrow content patterns to the entry's paths; `times_shown` misses digest principles and `mem show` reads.
- **Left for the person:** pushing.

## Status (2026-12-05, 15:20 UTC)

- **On `main`, plugin 0.11.5, nothing pushed** (the person pushes). `wrapup/05-review` is merged:
  - Codex code review and security audit, all fixed or documented in [code-review.md](code-review.md) (0.11.2–0.11.4);
  - README read-through (layout and development sections brought up to date);
  - a haiku regression pass on 0.11.4: no regressions ([scenario-results.md](scenario-results.md));
  - a realistic C/CMake trial over 12 Sonnet sessions ([trials/c-cmake.md](trials/c-cmake.md)): three rules recorded, recalled and followed; one bug found and fixed (a `strength = "note"` rule's command no longer counts as a break, 0.11.5).
- **Next:** the person's own try, then packaging (`handin`). The video and its project are deferred until after sign-off.
- **Follow-ups from the C/CMake trial** (not done):
  - file edits made through Bash scripts skip path- and content-scoped rules;
  - `failed_runs.json` keys are whole commands, not size-capped (a 3 KB heredoc of source was stored);
  - headless `-p` output shows only the proposal, not the work summary before it;
  - the mem skill could ask for team-wide wording of environment gotchas, and say how a new rule file gets committed.
- **Left for the person:** pushing.

## Status (2026-12-05, 23:45 UTC)

- **On `main`, plugin 0.11.1, nothing pushed** (the person pushes). 0.11.1 fixes a secret-scan gap in the same-code signal, found after the 0.11.0 merge (drift log, wrapup/04b). Since the last status:
  - `wrapup/01` tidy;
  - `wrapup/02` fixtures for Python, Node, Rust and Godot (`scripts/make-stack-fixture`);
  - `wrapup/03` a scenario runner, scorer and summariser in `scripts/scenarios/`, with results on four stacks and three models in [scenario-results.md](scenario-results.md);
  - `wrapup/04` flakes by fact (a fail then a pass on the same code fingerprint is a ledger sighting).
- **Next session: `wrapup/05-review`.**
  - a `/code-review` of the whole plugin;
  - a README read-through against what is built;
  - fixes;
  - more automated testing (the person: "we don't have a week, but we will do extensive testing").

  Then the person's own try, then packaging (`handin`). The video and its project are deferred until after sign-off.
- **R&D, all written up in `docs/rnd/`:**
  - masked exit codes: reading printed codes was built;
  - lone failures: left as a documented limit;
  - same-code flakes: built.

  Their prototype branches (`rnd/masked-exit-codes`, `rnd/lone-failures`, `rnd/same-code-flakes`) are deliberately unmerged.
- **What testing showed** (scenario-results.md, rnd/):
  - stated rules recorded and followed: 12/12 on haiku, Sonnet and Opus;
  - no false positives in ordinary work;
  - quirk learning improves with the model (Opus 4/4);
  - every model hides exit codes in about half its test commands, which reading printed codes partly recovers;
  - flake detection by fact is precise, but its real-world catch rate is unproven, and the common case of a failure, then edits, then a pass still reads as a fix.
- **Running the scenarios again:** `scripts/scenarios/all <out> [model] [effort]`, then `scripts/scenarios/score.py <out>` and `scripts/scenarios/summarise.py <out>`. Haiku costs about $0.20 a set, Sonnet about $4, Opus at medium effort about $9 (Claude Code's own estimate at API prices).
- **Follow-ups:**
  - an opt-in setting to refuse commands that hide their exit code (R&D: sees everything, about +50% turns);
  - grouping same-code sightings by the failing test, not the command, if real use shows merged causes;
  - shared test fixtures in `conftest.py` (decided against for now: the 20 differ).
- **Left for the person:** pushing.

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
