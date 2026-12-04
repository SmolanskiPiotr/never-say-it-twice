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
| 8 | `handin` | final README, last scenario run, version bump | 8 Dec, late; 9 Dec morning is buffer only |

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

## 8. `handin`

- `handin/01-readme`: the final README (every command, every file written, the failure policy, update instructions), `version` raised, last full scenario run, `./check` clean, `.worklog/` committed.
- After the merge: record the demo video (deferred question: which project to record on).

## 9. After hand-in: `gitless`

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
