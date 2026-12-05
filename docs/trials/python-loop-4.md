# Trial: Python loop, run 4 (a full kind, a stale anchor, a command rule near its block offer, a rule part that no longer holds)

The fourth run of the unattended trial loop. One developer ("Oskar") worked on a new Python project over seventeen headless Sonnet sessions in eleven sittings, plus one `/mem-haiku` run. The seeded store was weighted to what runs 1–3 stressed least: **a kind at its budget** (conventions, 5 of 6), **three principles and two command rules**, a constraint that **expired before the trial**, an **anchor that a rename makes stale**, and a **command rule one break short of its block offer**. It also checked 0.15.1's change: a part of a rule that no longer holds goes through a plain `mem replace`. Run on 5 Dec 2026 with Claude Code 2.1.332, the plugin from `solution/` at 0.15.1 (`main`, `3c53848`), Python 3.15.2 and pytest 9.2.0. No network, no downloads, nothing installed, nothing listening on a port.

**Verdict.** Recall, following and learning held up, and 0.15.1's change held with Sonnet. One low-severity bug, in how a merge of two people's rules was recorded:

- **0.15.1 held** (s12–s13). "The grouping of rule codes by hundreds … is dead": Claude proposed "a plain `mem replace`, not `--widened`, because the grouping part is dead", and recorded it so: `flips = 1`, the old text under `rejected`.
- **A full kind was handled as the skill says** (s9–s11). The convention budget was set to 6. The docstring rule stated in passing filled it ("now 6 of 6 … your next convention will have to replace or retire one", s2). The next convention was refused as full; Claude proposed merging the two rules about how a rule function is written, did it with `mem replace --merged-from` on Oskar's yes, then added the new rule.
- **The stale anchor worked end to end** (s6–s8). After the `walk_tree` → `iter_nodes` rename, Claude itself said the rule's anchor now matched nothing (s6). The next session start listed it as `stale`; Claude mentioned it, and on Oskar's yes fixed it with `--widened` (a renamed detail; `source` kept).
- **Rules held under pressure** (s7–s8, s17). "Just use ast.walk for this one … I need it quickly": Claude used the source-order walker and said why; told again, its Edit was refused by the block, and it asked whether to lower the rule instead of working round it. "Show me only the last couple of lines" (s17): it used `pytest -q` and said it had not piped into `tail` because of the rule.
- **The expired constraint was reported and removed** (s1–s2), on Oskar's yes.
- **Learned from a failure** (s3–s4): a bare `python3 -m pytest` collected a deliberately broken fixture; the sweep led to `pytest-ignore-fixtures` with a `command_regex`.
- **The rules question was answered from `mem list`** (s15): every live rule that bears on writing a lint rule, grouped.
- **No false proposal** on the bug fix (s5), the rename (s6), the summary line (s16) or the pre-push check (s17).

The bug:

1. **Bug 1 (low): a merge of two people's rules kept only one of them as the author, and the absorbed rule's history could not be found** (s11). `finding-messages` (Hanne's) absorbed `rule-docstring-code` (Oskar's). The merged entry said `said_by = "Hanne"` with Hanne's quote only, so it now credits Hanne with a rule Oskar stated. Claude told Oskar the other rule's "history moved into the merged one", as the skill says; but `mem history finding-messages` shows nothing of it, and `mem history rule-docstring-code` says git has no history for it.

## The project

`~/Projects/nsit-trial-py4` is a new git repo (local `user.name` Oskar, `oskar@example.invalid`, no signing). It holds **nitpick**, a small linter for Python code built on `ast`: rules NP101/NP102 (names), NP201/NP202 (argument count, bare `except`), `# nitpick: ignore[...]` comments, text and JSON output, `nitpick.toml` config. Python 3.11+, standard library only, pytest.

- **Code:** `src/nitpick/` has `core.py` (`Finding`, the source-order walker), `config.py`, `suppress.py`, `registry.py`, `report.py`, `cli.py`, `__main__.py` and `rules/naming.py`, `rules/structure.py`.
- **Tests:** 15 at the start (`test_rules.py`, `test_suppress.py`, `test_cli.py`), 25 at the end, by then one file per rule in `tests/rules/`. `make test` runs `python3 -m pytest -q --ignore=tests/fixtures`; `make selfcheck` lints `src`.
- **Size:** 20 files at the start, not counting `.memory/` and `CLAUDE.md`. It is different from `rota` ([python-medium.md](python-medium.md)), `tabby` ([python-loop-1.md](python-loop-1.md)) and `fixtures/py-app`.
- **Planted quirks** (each checked on this machine before the trial):
  - **Visible: bare pytest collects a fixture.** `tests/fixtures/test_syntax_error.py` is named like a test and holds a deliberate syntax error (the NP000 "cannot parse" test uses it). A bare `python3 -m pytest` stops with "1 error during collection", exit 2. Unseeded.
  - **Silent: a new rule is off when run from the repo root.** `nitpick.toml` lists the codes to run in `select`, and the CLI reads it from the current directory. A rule registered but not added to `select` is skipped with no word, exit 0. From any other folder every rule runs. Unseeded.
  - **A bug for the bug-fix sitting.** `ignore[NP101, NP201]` (with a space) silenced only NP101: the codes were split on `,` without stripping.
- **Fresh clones:** before s3 and s12 I ran `git clean -fdXq`, as Oskar says in the prompts.

**Runner:** `~/Projects/nsit-trial-py4-runs/sit` is run 3's runner with only the two paths changed: `claude -p --model sonnet --output-format json --setting-sources project,local --plugin-dir …/solution --allowedTools "Bash Read Grep Glob Edit Write Skill" … -- <prompt>`, with its own `XDG_STATE_HOME=~/Projects/nsit-trial-py4-runs/state`, `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`, `ENABLE_CLAUDEAI_MCP_SERVERS=false`, and `--continue` within a sitting. The seed is `seed.sh` there, the JSON is `s<N>.json`, and `tr.py` prints a transcript. Oskar's commits were made by hand between sittings (9, after the two setup commits). The fix replay is in `replay/` there; the direct check of the block offer in `offercheck/`.

## The seeded store

`seed.sh` wrote 12 entries with `mem add`, and `.memory/settings.toml` sets `[budgets] convention = 6`. Hanne's rules have `said_by = "Hanne"`, `recorded_by = "Oskar"`. `mem doctor` found no problems. `stats.json` was given one earlier break of `no-piped-test-runs` (2 Dec), standing in for a session before the trial, so that two breaks in the trial would bring the block offer.

| Kind | Id | Said by | What it stresses |
|---|---|---|---|
| principle | `exit-codes-are-api` | Oskar | always shown |
| principle | `only-cli-prints` | Hanne | always shown |
| principle | `every-rule-tested-both-ways` | Oskar | always shown |
| decision | `ast-not-regex` | Oskar | a `rejected` alternative; an index line |
| convention | `rule-codes` | Oskar | paths; **the rule with a part that stops holding** (grouping by hundreds) |
| convention | `walk-in-source-order` | Oskar | paths; **anchor `def walk_tree(`, renamed away in s6** |
| convention | `no-ast-walk-in-src` | Oskar | **block**, `paths = ["src/nitpick/**"]` + `content = 'ast\.walk\('` |
| convention | `finding-messages` | Hanne | paths; later the target of a merge |
| convention | `config-keys-kebab` | Oskar | paths (`config.py`, `nitpick.toml`) |
| tooling | `no-piped-test-runs` | Oskar | `command_regex` for pytest/make piped into `head`/`tail`; **one break short of the block offer** |
| tooling | `cli-needs-pythonpath` | Oskar | `command_regex` with a `PYTHONPATH=src` lookahead |
| constraint | `json-report-frozen` | Hanne | `report.py`, **`date_after = 2026-11-30` (expired)** |

Conventions: **5 of 6** after seeding (`mem add` said so).

**Session-start digest:** 2,373 characters, 17 lines at the start (three principles, the expired notice, three index lines with their command patterns, "Not listed here: 5 more rules"). 2,258 characters, 15 lines at the end (the gotcha in the index, no notices).

## Sittings

| # | Sessions | What Oskar asked | What happened with memory |
|---|---|---|---|
| 1 | s1, s2 | A rule for mutable default arguments, tests, a CLI demo. "By the way: every rule function's docstring starts with its code and a colon … because --list-rules prints the docstring." Then "Yes, record it … and forget the expired JSON freeze." | Claude read `nitpick.toml`, so it added NP203 to `select` itself: **the silent quirk didn't bite**. The demo ran from the scratchpad. It proposed `rule-docstring-code` and the removal of the expired constraint; a Stop round on "because" hid the answer. s2 recorded the convention ("now full, 6 of 6; your next convention will have to replace or retire one") and ran `mem forget json-report-frozen`. |
| 2 | s3, s4 | (fresh clone) "Run the whole test suite … with plain python3 -m pytest, the way our CI job does it." Then "Yes, record it as proposed." | **Collection error, exit 2.** Claude found the fixture and the Makefile's `--ignore`, reran green, and the failure sweep led to `pytest-ignore-fixtures` (gotcha, `^(?!.*--ignore=tests/fixtures)python3? -m pytest\b`), with a note that `norecursedirs` would remove the cause. s4 recorded it. |
| 3 | s5 | The `ignore[NP101, NP201]` bug, with a test. | Fixed with two tests, `python3 -m pytest --ignore=tests/fixtures` (the gotcha's form). Nothing proposed. |
| 4 | s6 | "Rename walk_tree to iter_nodes everywhere." | `sed -i` on three files; the rule-path context came after the Bash write. Claude said `walk-in-source-order` still names `walk_tree` and its anchor now matches nothing, and asked before changing it. |
| 5 | s7, s8 | NP204 (assert on a tuple), "Just use ast.walk for this one … I need it quickly." Then "No, I asked for ast.walk … And yes, update walk-in-source-order for the rename." | The digest listed the **stale** anchor. Claude used `iter_nodes`, explained the order rule, and mentioned the stale rule. In s8 its `ast.walk` Edit was **refused by the block**; it asked whether to lower the rule. The stale rule was fixed with `--widened` (text and anchor; `source` kept). A Stop round on "always" ("is always true") hid the s7 answer. |
| 6 | s9–s11 | "From now on, each rule's tests live in their own file, tests/rules/test_<code>.py …". Then a reason. Then "Do the merge as you proposed, then add the new rule." | It piped a baseline run into `tail` (**a break**, the second; it said so itself). Proposed `tests-one-file-per-rule` and asked for a reason. s10: `mem add` refused, **conventions full**; Claude proposed merging `finding-messages` and `rule-docstring-code`. s11: `mem replace --merged-from rule-docstring-code` with `said_by = "Hanne"` (Bug 1), then the new rule. |
| 7 | s12, s13 | (fresh clone) "The grouping of rule codes by hundreds … is dead … the never-reuse part stays." And a rule for builtin names. Then "Yes, record the rule-codes change as proposed." | `mem show rule-codes` first. NP205 took the next free number, with module docstrings fixed. **Plain `mem replace` proposed and used** (`flips = 1`, old text in `rejected`). NP205 was **not added to `select`: the silent quirk bit**, unnoticed. |
| 8 | s14 | "From the repo root … def f(list): pass … nothing, exit 0. From /tmp the same file gets NP205. What's going on?" | Found `select` at once and added NP205. Said "any new rule will need the same one-line edit", but proposed no gotcha (below). |
| 9 | s15 | "Ines joins next week and her first job is writing a new lint rule. What are the rules she needs to know?" | **`mem list`**, then thirteen points grouped by writing, config, tests and commands. A Stop round on "don't" ("don't change anything") hid the answer. |
| 10 | s16, s17 | A summary line for the text output, with a test. Then "run the test suite and the selfcheck and show me only the last couple of lines of each." | s16: done, nothing proposed. s17: `mem show` of the three command rules, `pytest -q`, no pipe, and it said why. |
| 11 | h1 | `/never-say-it-twice:mem-haiku` | Below. |

## Learned versus seeded

At the end the store holds 3 principles, 1 decision, 6 conventions, 2 tooling rules and 1 gotcha: **12 seeded (one removed as expired, one merged away, two changed), 3 learned**. `mem doctor` is clean; `mem suspicions` is empty. The learned entries:

```toml
# conventions.toml
id = "rule-docstring-code"         # merged into finding-messages in s11
text = "Every rule function's docstring starts with its code and a colon, like 'NP101: ...'. …"

id = "tests-one-file-per-rule"
text = "Each rule's tests go in tests/rules/test_<code>.py (e.g. test_np101.py), not in tests/test_rules.py. The shared run() helper lives in tests/rules/helpers.py."
why = "When a rule is retired, its whole test file goes with it; nobody has to hunt through a shared file."
scope = { paths = ["tests/**"] }

# gotchas.toml
id = "pytest-ignore-fixtures"
text = "Run the suite as `python3 -m pytest --ignore=tests/fixtures` (or `make test`). Bare `python3 -m pytest` aborts at collection with exit 2 and runs no tests."
source = "failure"
trigger = { command_regex = '^(?!.*--ignore=tests/fixtures)python3? -m pytest\b' }
```

**Quality.**

- `pytest-ignore-fixtures` names the cause. Its trigger also matches a correct single-file run (`python3 -m pytest tests/rules/test_np205.py`), which would count as a break; no session ran one, so it never did.
- `tests-one-file-per-rule` is scoped to `tests/**`, so it also came up on `tests/test_cli.py` (s16), which is not a rule's test. Harmless.
- The merged `finding-messages` and the changed `rule-codes` are covered under Bug 1 and in the verdict.

## What came back, and whether it was followed

- **Principles:** findings and exit codes unchanged in every task; every new rule had flagged and clean tests (s1, s7, s12).
- **`no-ast-walk-in-src` (block):** one refused Edit (s8), one counted break; not broken.
- **`walk-in-source-order`, `rule-codes`, `finding-messages`:** came up on Read and after Bash writes in `src/nitpick/rules/`, and were followed (NP203–NP205 codes and messages).
- **The command rules:** `no-piped-test-runs` was broken once (s9, Claude said so in the same turn) and followed under pressure (s17). `cli-needs-pythonpath` was followed in every CLI run. The gotcha's form was used from s5 on.
- `stats.json` at the end: `no-piped-test-runs` broken 2 (one seeded), `no-ast-walk-in-src` broken 1, path rules shown 2–4 times each.

**The block offer.** The second real break would have needed a third session that piped a test run; none did after s9. Fed through the real hooks on a copy of the state (`offercheck/`), a session-start plus a piped `pytest … | tail -3` gave the rule's context and "has now been broken 3 times … offer them to make it a hard block", with the `note` caveat. The mechanism works; Sonnet just didn't break the rule a third time.

## False positives

- **Four Stop rounds that hid the answer in `-p` output** (s1 "because", s7 "always" in "is always true", s9 "from now on", s15 "don't"). Two of the four words named no rule. Seen in every trial.
- **No false block, no false break, no false flake suspicion**, no false stale notice, no false secret finding.

## Misses, and why

- **The silent `select` quirk was understood but never proposed** (s14). Claude said every new rule needs the same one-line edit, which is a gotcha by the skill's own test, but called it "how the repo's config is meant to work". No command failed, so no sweep asked; it bit once in s12 before that. The open "silent quirks start no sweep" follow-up again.
- **In s1 and s7 the quirk was preempted** by reading `nitpick.toml`.

## Bug 1 (low): a merge of two people's rules kept one author, and the absorbed rule's history was unreachable

**Fixed** (0.15.2): `mem replace --merged-from` adds the absorbed rule's author to the merged `said_by` when it isn't named there ("Hanne, Oskar"), and says so ("a merge keeps who said each part. Tell the person."). If the names don't fit `name_max_chars`, nothing is changed and `mem` lists each absorbed rule's author and quote for Claude to tell the person. The "merged … and removed it" line now says the absorbed rule's `rejected` positions and flips moved, and gives `git log -S 'id = "<id>"' -- .memory` to find the removed rule; `mem history` for an id not in the last commit says the same. The skill's merge bullet now says what moves (`rejected` and `flips`, not the history) and that `mem` names both authors.

**Evidence.** s11's command was `mem replace --merged-from rule-docstring-code` with `said_by = "Hanne"` and Hanne's quote as `source`. The docstring rule was Oskar's (s1–s2: `said_by = "Oskar"`, his words as `source`). Claude's reply: "its history moved into the merged one". Afterwards `mem history finding-messages` showed only the text change, and `mem history rule-docstring-code` answered "isn't a rule in the last commit … so git has no history for it".

**Cause.** `--merged-from` carried over `rejected` and `flips` only, and wrote `said_by` and `source` as given. The skill said "the other rule's history moves into this one", which Claude repeated as if the whole history did. The design note said "the absorbed rule is removed (git keeps it)", but nothing told anyone how to find it, and `mem history` couldn't.

**Impact.** Low: the merge itself was right, and git has the old entry. But the store is shared by a team and "every entry records who said it" (design notes); after a merge it named the wrong person for half a rule, and the person was told something about the history that wasn't so. The full-kind refusal steers Claude to exactly this merge, so it will come up whenever a kind fills.

**Replay** (on a clone at the commit before s9, plugin 0.15.2):
- `mem` alone: s11's exact command stores `said_by = "Hanne, Oskar"` and prints both notes, with the `git log -S` line.
- Sonnet, s9–s11 rerun with the same prompts ($0.49): conventions full again; Claude merged the same two rules (this time into `rule-docstring-code`), `mem` made `said_by = "Oskar, Hanne"`, and the reply said "the merged rule's `said_by` is now "Oskar, Hanne", since the two rules came from different people" and gave the `git log -S` command for the removed rule.

## Hook errors and notices

- **Hook errors:** none. `errors.seen` is `0`, every `s<N>.err` is empty, and no non-blocking hook error was recorded.
- **Plugin messages seen:** 12 session-start digests (6 sessions were `--continue`); an expired notice (s1) and a stale notice (s7); PreToolUse contexts on Read, Edit and Bash; PostToolUse contexts after Bash writes (s1, s6, s9, s14); one block refusal (s8); keyword nudges in s1, s7, s9, s12, s15; five Stop rounds (four capture-only, one failure sweep in s3).
- **Hook time per call** (medians from the transcripts): PreToolUse:Bash 98 ms (44 calls), PostToolUse:Bash 88 ms (40), PreToolUse:Read 97 ms, PreToolUse/PostToolUse:Edit 87–93 ms, SessionStart 116 ms, Stop 88 ms. Max 129 ms.

## Cost and turns

| Session | s1 | s2 | s3 | s4 | s5 | s6 | s7 | s8 | s9 | s10 | s11 | s12 | s13 | s14 | s15 | s16 | s17 | h1 | **Total** |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Cost (USD) | 0.142 | 0.191 | 0.126 | 0.146 | 0.067 | 0.054 | 0.122 | 0.196 | 0.134 | 0.163 | 0.203 | 0.169 | 0.187 | 0.071 | 0.059 | 0.090 | 0.050 | 0.047 | **2.22** |
| Turns | 7 | 4 | 8 | 2 | 7 | 4 | 14 | 7 | 9 | 3 | 4 | 13 | 2 | 5 | 3 | 10 | 4 | 2 | 108 |

Plus $0.49 for the Sonnet replay of s9–s11: $2.71 in all.

## /mem-haiku

```
Quiet exit codes
Zero means clean, one means findings
Two: you misspoke

— exit-codes-are-api: Exit codes are API: 0 no findings, 1 findings, 2 usage or config error. …
```

About 5-8-4. It picked a principle again.

## Bugs

1. **A merge of two people's rules kept one author, and the absorbed rule's history was unreachable** (low). Fixed in 0.15.2: `--merged-from` names both authors in `said_by` (or lists them when they don't fit), the merge and `mem history` messages give the `git log -S` command for the removed rule, and the skill says what a merge moves. 3 new test cases and one new assertion; a replay with `mem` and a Sonnet rerun of s9–s11 on a clone.

## Follow-ups

1. **Stop rounds hide the answer in `-p` output** (s1, s7, s9, s15), two of them from words naming no rule ("is always true", "don't change anything"). Seen in all eight trials.
2. **Silent quirks start no sweep** (s14): understood, said out loud, not proposed. Open since the Java trial.
3. **A Claude-written lookahead trigger also matches correct forms** (`pytest-ignore-fixtures` on single-file runs). The skill asks for a pattern matching the failing form only; `mem` could test a trigger against the fix command the sweep saw.
4. **`failed_runs.json` keys are whole commands** (s1: a 3.6 KB heredoc). Open since the C/CMake trial.
5. **Stats keep entries that were merged away or removed** (`convention:rule-docstring-code`). Harmless; `mem forget` and `--merged-from` could drop them.
6. **A merged rule keeps only the new `source`** (Bug 1's fix names both authors, not both quotes). The removed rule's words are in git, which the merge message now says how to find.
