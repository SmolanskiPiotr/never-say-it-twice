# Plan

The build order for [architecture.md](architecture.md), as stacked step branches. Written 2026-12-04 at 13:45 UTC. Deadline: **9 Dec 2026, 08:00 UTC** (09:00 CET).

## How to read this

- A **feature** is a group of steps that ends with a `--no-ff` merge to `main`. A **step** is one branch, `<feature>/<NN>-<step>`, made from the previous step's tip, committed and pushed.
- Every step has a **definition of done (DoD)**; the step stops there. Every step also has to pass the static and unit gates: `ruff check`, `ruff format --check`, `mypy --strict`, `pytest`.
- Before each merge to `main`: the rules checklist, the drift-log entries for the feature, `./check`, a try on the fixture project, the maintenance pass and the scenario tests. The result goes in the merge commit message (see `CLAUDE.md`).
- The order is chosen so that `main` holds something worth scoring as early as possible. Each merge adds one or two of the six jobs.

| # | Feature | Jobs it serves | Target merge (UTC) |
|---|---|---|---|
| 0 | `bootstrap` | (makes `./check` pass) | 4 Dec, evening |
| 1 | `store` | keep the instructions clean (part), remember (part) | 5 Dec |
| 2 | `recall` | remember what was agreed; apply a rule only where it belongs | 6 Dec |
| 3 | `failures` | learn from what went wrong | 7 Dec |
| 4 | `expiry` | know when a rule stops applying | 7 Dec |
| 5 | `enforce` | stop a rule being broken again; check scripts (extension) | 8 Dec |
| 6 | `tidy` | keep the instructions clean (rest): doctor, replace with `rejected` | 8 Dec |
| 7 | `extras` | extensions: `/mem-haiku`, `/mem history` | 8 Dec, if time |
| 8 | `gotchas` | learn from what went wrong (rest): the gotcha definition, intermittent failures | 7 Dec (added 5 Dec) |
| 9 | `handin` | final README, last scenario run, version bump | 8 Dec, late; 9 Dec morning is buffer only |

If time runs short, drop from the bottom: `extras` first, then the check-script half of `enforce`. `failures` comes before `expiry` because it has the clearer demo moment.

## 0. `bootstrap`

| Step | What | DoD |
|---|---|---|
| `bootstrap/01-skeleton` | `pyproject.toml` (dev config only: ruff, mypy strict, pytest, target py3.8); `solution/bin/mem` (version check, sys.path, `mem --version`); `lib/nsit/` package skeleton; `scripts/dev-check` (runs all four gates) | `scripts/dev-check` passes; `mem --version` runs on Python 3.8+ (checked with `uv run --python 3.8`) |
| `bootstrap/02-vendor` | `solution/vendor/requirements.txt` (tomli pinned with hash), `scripts/vendor.sh`, vendored `tomli` with its licence; `core/tomlread.py` picks `tomllib` or `tomli` | the script is idempotent (running it twice gives no diff); `pip-audit` is clean; a read test passes on 3.8 and 3.12+ |
| `bootstrap/03-probe` | A throwaway probe plugin in `tests/probe/`: hooks that log their stdin and print a `systemMessage`, plus a `mem` skill. Run with `claude -p --plugin-dir`. Answers the three open questions in `claude-code-facts.md`. | the three answers are written into `claude-code-facts.md`; the design is changed (and drift-logged) if any answer is "no" |
| `bootstrap/04-fixture` | `fixtures/demo-app/`: a small C# minimal-API project of our own (a few endpoints, a migrations folder, a tests project, a `run-tests.sh`, one deliberately awkward build quirk to learn from). `scripts/make-fixture` copies it into a temp folder and makes a fresh git repo with a little history, so every scenario starts clean. | `scripts/make-fixture` gives a repo where `dotnet build` passes; no client code |
| `bootstrap/05-readme` | Our own README: what it will do, status, install command, what it writes and where, "no network calls, no background processes", Python ≥ 3.8 needed | `./check` has no FAIL |

## 1. `store`: the rule files and the one write path

| Step | What | DoD |
|---|---|---|
| `store/01-model` | `core/model.py`, `core/validate.py`, `core/settings.py` (built-in defaults, override merge), `io/clock.py` | unit tests: every per-kind rule, UTC-only timestamps, length limits, settings overrides |
| `store/02-blocks` | splitting a file into a preamble and `[[entry]]` blocks; parsing each block | a file with comments and hand formatting splits and joins back byte-identical |
| `store/03-writer` | `core/tomlwrite.py`, the canonical block writer | render(parse(block)) == block for canonical blocks; every field type is covered by a table of cases |
| `store/04-secrets` | `core/secrets.py` and a sample corpus (must refuse / must allow) | the corpus passes; the matched value never appears in output or exceptions |
| `store/05-io` | `io/store.py` (lock, re-read under the lock, block edit, temp file + `os.replace`, re-validate with rollback), `io/state.py` (XDG folder, repo id), `io/git.py` (user name, with timeouts) | integration tests in a temp git repo, including two processes writing at once |
| `store/06-mem-write` | `mem add`, `mem replace`, `mem forget`: TOML on stdin, provenance stamped, secret gate, similar check, budgets, exit codes | CLI tests for each refusal path; the printed block matches the file |
| `store/07-mem-read-init` | `mem status`, `list`, `show`, `init` (`.memory/`, `settings.toml` with every default commented, the CLAUDE.md managed block, the `.gitattributes` block) | `init` is idempotent and never touches text outside its markers |

At merge: rules can be written and read by hand with `mem`, but nothing is automatic yet.

## 2. `recall`: bringing rules back, in the right place

| Step | What | DoD |
|---|---|---|
| `recall/01-wrapper` | the hook wrapper: stdin, deadline, stdout guard, fail-open `systemMessage` once per kind per session, `errors.log`, session file; `hooks/hooks.json` | hook-contract tests: an injected exception exits 0 with the message; the deadline fires; stray prints don't corrupt the output |
| `recall/02-session-start` | the digest: principles in full, the task index, notices; budget enforced; clean-up of old session files | contract tests with recorded payloads; the digest stays within budget with 200 entries |
| `recall/03-pre-tool-use` | path and content matching for Read/Edit/Write/MultiEdit/NotebookEdit; shown once per session; `stats.json` | contract tests; the latency budget is asserted |
| `recall/04-skills` | `skills/mem` (propose → confirm → `mem add`; "remember…", "forget…"), `skills/principles`, `skills/gotchas` | bare `/mem` works under `./try-plugin` (per the probe) |
| `recall/05-capture` | the UserPromptSubmit keyword nudge, the capture flag, the Stop sweep (once per turn, `stop_hook_active`) | contract tests; scenario: a decision in passing is proposed, accepted, and back in the next session |

At merge: scenarios for jobs 1 and 3 pass on the fixture.

## 3. `failures`: learning from what went wrong

| Step | What | DoD |
|---|---|---|
| `failures/01-capture` | PostToolUseFailure: the candidate (filtered, truncated, secret-gated); pairing with a later success in PostToolUse; PreCompact keeps candidates | contract tests with recorded failure payloads |
| `failures/02-propose-and-recall` | the Stop sweep proposes Gotcha/Tooling entries from pairs; `command_regex` matching in PreToolUse for Bash | scenario: the fixture's build quirk fails once, is learned, and is avoided next session |

## 4. `expiry`: knowing when a rule stops applying

| Step | What | DoD |
|---|---|---|
| `expiry/01-predicates` | `core/expiry.py` and the git facts (`branch_merged`, `anchor_gone`, `date_after`, `file_contains`) gathered once at SessionStart | unit tests with faked facts; integration tests in a real temp repo (merge, rename, deletion) |
| `expiry/02-stale-and-report` | expired entries are left out and reported as "propose removal"; stale anchors and triggers that match zero files are flagged | scenario: "leave the page alone until the redesign is merged", merge the branch, next session proposes removal |

## 5. `enforce`: stop a rule being broken again

| Step | What | DoD |
|---|---|---|
| `enforce/01-block` | counting `times_broken`; offering a raise to `block` at the threshold; `deny` in PreToolUse | scenario: a rule broken N times is offered as a block, accepted, and the next attempt is denied |
| `enforce/02-checks` | `check` commands, `mem trust` and the trust list, running in PostToolUse with a timeout, a notice for untrusted checks | an untrusted or changed script never runs; a failing check reaches Claude |

## 6. `tidy`: keep the instructions clean

| Step | What | DoD |
|---|---|---|
| `tidy/01-replace` | `mem replace` keeps `rejected` (one per alternative) and counts `flips` | unit tests for flip-flopping and for an old rule returning |
| `tidy/02-doctor` | `mem doctor`: validation, duplicate ids after a union merge, orphaned checks, triggers that match nothing, a secret scan, over-budget kinds; proposes fixes | integration test: two branches change one entry, merge with union, `doctor` flags it |

## 7. `extras` (extensions, only if time allows)

- `extras/01-haiku`: the `/mem-haiku` skill.
- `extras/02-history`: `mem history <id>` (wraps `git log -L` over the entry's block).

## 8. `gotchas`: quirks that bite every time, and ones that bite sometimes

Added 2026-12-05 after the final scenario run, where `dotnet build 2>&1 | tail` hid a failure, and a talk with the person about what a gotcha is.

- **A gotcha** is a non-obvious quirk of the environment, not of the work in hand, whose cause will still be there next time. It may bite every time (a post-compile step that rejects a legitimate `#if DEBUG`), or only sometimes (two post-build steps that race; one wins 3 times in 4). Not a gotcha: a typo, Claude's own wrong assumption, a one-off blip. It is found by meaning, by Claude, often without any failing command (Godot runs `_ready` child-first; nothing exits non-zero).
- **A suspicion** is an intermittent failure seen once or a few times: too little evidence to stop and investigate, too much to forget. Suspicions live in a small local ledger (`suspicions.json` in the state folder, never in the repo, never committed).
  - Keyed by meaning: Claude names each one (a short id and a sentence) and may give a `command_regex` for the commands that exercise it. No command-text key: one command can hide several flakes (one flaky test of 400), and several commands can hit one.
  - Scored without dates: a new suspicion starts at `flake_weight` (k); Claude adds k when it judges a failure to be that suspicion again; code subtracts 1 for each clean run of a command matching its regex. At 0 it's removed. With k = 5, a flake rarer than about 1 in 6 fades by itself; 1 in 4 climbs and is raised at about its 4th sighting (`raise_at` 10; changed from 15 on 2026-12-05, when the test showed 15 needed about 8). No runs, no change, so a lull ages nothing. A suspicion with no regex loses 1 per session.
  - A pipeline (`|`, not `||`) never counts as a clean run: its exit code is the last command's.
  - Bounded: at most `max` suspicions (20); when full, the lowest score goes. One line each: id, text, regex, score, `flakes`, `runs`, `last_flake_utc`, a scanned error excerpt. Any secret finding drops the text, as with failure records.
  - Quiet by design: noting a suspicion asks the person nothing. Only a score at `raise_at` is raised, at Stop, at most one per session: "failed and passed unchanged 5 times in 22 runs; look into it now?" Yes: Claude investigates, and a gotcha goes through the normal proposal. No: the score goes back to k and the suspicion is marked dismissed. `raise = false` keeps the ledger but never asks. `mem status` counts them; `mem suspicions` lists them.

| Step | What | DoD |
|---|---|---|
| `gotchas/01-definition` | The definition above in the `mem` skill (with the two examples and the "lasting cause" test), the session-start index line and the Stop failure sweep text; `design-notes.md` section 7 | skill and sweep-text tests assert the definition; one headless try where Claude proposes a gotcha found without a failing command |
| `gotchas/02-sweep-levels` | A `[gotchas] sweep` setting, how hard Stop looks for gotchas: `failures` (default, today's behaviour: only turns where a command failed), `long_turns` (also turns with at least `long_turn_tool_calls` tool calls; a count, not a file-type rule, so it holds in any language), `all_turns` (every turn that used a tool). Every level asks the same narrow question (see design notes, "Sweep levels"): a cause **confirmed** this turn, with the evidence; "none" is the expected answer. The CLAUDE.md managed block gets one line: propose a gotcha when you confirm one. The README explains each level, what it costs (an extra Claude round on the turns it covers) and who it suits | contract tests per level; the false-positive scenarios below propose nothing at `all_turns`; try 3 of 01 without its stray failure proposes the gotcha at `long_turns` |
| `gotchas/03-ledger` | `core/suspicions.py` (pure scoring: add, flake, clean run, session decay, cap, raise, dismiss), `io/suspicions.py` (locked JSON in the state folder), `[suspicions]` settings (`flake_weight`, `raise_at`, `max`, `raise`), `mem suspect` (TOML on stdin; again by id adds k; `--dismiss`, `--drop`), `mem suspicions`, the count in `mem status` | unit tests: a fixed 1-in-4 sequence climbs to `raise_at`, a 1-in-10 one reaches 0; the cap drops the lowest; a secret is refused; dismiss resets; a damaged ledger is reported, never half-read |
| `gotchas/04-ledger-hooks` | PostToolUse: a failure followed by the identical command passing with no Edit/Write in between is marked `rerun_passed`; a clean, non-pipeline run matching a suspicion's regex counts down. SessionStart: regex-less suspicions lose 1. Stop: the sweep shows `rerun_passed` failures with the ledger index and offers "a suspicion" next to "a gotcha or tooling" and "nothing"; it raises at most one suspicion at `raise_at` per session | contract tests for each; a scenario on the fixture with a seeded flaky step (fails on every 4th run, by a counter file) that ends in a raised suspicion and a gotcha proposal |

**Before 03 and 04 are built, decide again** (2026-12-05): the ledger is the biggest addition to the hooks in this feature, and the deadline is close. If it's cut, it moves to "After hand-in" with its design kept.

**Testing for false positives (the person's note, 2026-12-05).** Catching gotchas is half the test; the other half is not inventing them. Every step in this feature that changes when or how Claude is asked also runs headless scenarios where there is **nothing** to keep, and passes only if nothing is proposed and no busy work is done (no extra investigation, no "let me double-check the environment"):
- an ordinary bug fix: a test fails because of the code, Claude fixes the code;
- a typo in a command, corrected on the next try;
- a one-off failure with no lasting cause (a file Claude had not created yet);
- a long, uneventful turn (a refactor across several files, all green).

The count of proposals across these is recorded in the drift log with each step; the target is zero.

At merge: version 0.9.0. If time runs short, `01` and `02` are worth merging alone; `03` and `04` go together.

## 8b. `wrapup`: sign-off readiness (added 2026-12-05)

The person: the video and its project are deferred until after sign-off; before their own try, "quite a bit of automated testing by you on different stacks. I am a one trick pony and testing this just on .NET loop can skew the project."

| Step | What | DoD |
|---|---|---|
| `wrapup/01-tidy` | The small follow-ups: `state_dir_of` moves out of `trust_command.py`; the block notice wording; `Kind.from_file_name` and `stale.unshown_sessions` used or removed; the marketplace description; shared test fixtures in `tests/conftest.py` | gates pass; `claude plugin validate .` has no warning; no behaviour change |
| `wrapup/02-stack-fixtures` | Four small fixtures of our own, each with a real quirk of its stack: `fixtures/py-app` (plain `pytest` can't import the `src/` layout; `make test` works), `fixtures/node-app` (plain `node --test` also runs a smoke test that needs a server; `npm test` works), `fixtures/rust-app` (plain `cargo test` builds a broken legacy crate; `cargo test -p shelf` works), `fixtures/godot-app` (a fresh checkout can't resolve `class_name` types until `godot --headless --import` has run; and a child's `_ready` runs before its parent's). Python and Node also get a test that fails about one run in three. `scripts/make-stack-fixture <stack> [dest]` makes a fresh repo of one | each fixture's quirk reproduces from a fresh copy, and its working form passes; no network needed |
| `wrapup/03-scenarios` | `scripts/scenarios/`: a headless runner (haiku) and a summariser, kept in the repo. Per stack: **A** learn a quirk (session 1), accept (2, `--continue`), recall (3, a new session avoids the failing form); **B** a rule stated in passing (1), accept (2), followed later in the right files (3); **C** an ordinary bug fix that must propose nothing and leave the ledger empty; **D** (Python, Node) the flaky test over several sessions | results in `docs/scenario-results.md`: per stack and scenario, what was proposed, recorded, recalled, and false positives; every miss explained; fixes as their own steps |
| `wrapup/04-same-code-flakes` | (added after R&D, [rnd/same-code-flakes.md](rnd/same-code-flakes.md)) A command that failed and later passed on the same code fingerprint is a ledger sighting, with no judgement; `suspicions.same_code` (on/off), `git.fingerprint_untracked_max`, `suspicions.commands_watched` | unit tests for the fingerprint and the sighting rules; a damaged table is reported, not half-read; a scenario pass on D, E, G with no false entries from real bugs |
| `wrapup/05-review` | A `/code-review` of the whole plugin, a README read-through against what is built, fixes | findings fixed or listed with a reason |

Merged at 04 as 0.11.0 (2026-12-05); `wrapup/05-review` starts the next session, with more automated testing. Then the person's own try, then packaging (`handin`).

## 9. `handin`

- `handin/01-readme`: the final README (every command, every file written, the failure policy, update instructions), `version` raised, last full scenario run, `./check` clean, `.worklog/` committed.
- After the merge: record the demo video (deferred question: which project to record on).

## 10. After hand-in: `gitless`

Decided 2026-12-04: assume git until the plugin is releasable, then do this as its own feature.
Today `mem` refuses outside a git repo, or without `git config user.name`.

- **Project root:** the git top level; else the nearest folder above with `.memory/`; else the folder Claude started in.
- **Who accepted a rule:** `git config user.name`; else a name saved once in the person's own config (`~/.config/never-say-it-twice/config.toml`, set with `mem whoami --set`). Never a silent fallback to the login name.
- **Repo id for local state:** the real path of the root.
- **Git-only features switch off with a notice once per session:** `branch_merged` expiry, `history`, and the merge checks in `doctor`.
- **Other version control** counts as "no git", except Jujutsu repos that share a `.git`.

## Risks to watch

- **Time.** The schedule has little slack. Running the scenario tests (`claude -p`) costs tokens and minutes, so they run once per feature, not per step.
- **The probe step may change the design.** It's done early on purpose.
- **Python 3.8 compatibility.** Every step's gates run on 3.8 as well as the system Python.
