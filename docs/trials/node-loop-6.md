# Trial: Node loop, run 6 (an everyday store, ordinary work, a merge in plain words)

The sixth run of the unattended trial loop. One developer ("Ines") worked on a new Node 22 project over sixteen headless Sonnet sessions in twelve sittings, plus one `/mem-haiku` run. As in run 5, the store held **eight everyday rules of mixed kinds** from two people, and most sittings were ordinary work that should propose nothing. It also checked 0.15.3's change: a merge of two people's rules asked for in plain words, without naming the skill. Run on 5 Dec 2026 with Claude Code 2.1.332, the plugin from `solution/` at 0.15.3 (`main`, `5f2fe03`) and Node 22.23.1 (built-ins only). No network, no downloads, nothing installed, nothing listening on a port.

**Verdict. No bugs.** Everyday work stayed quiet and correct, every rule that came up was followed, and 0.15.3's change held:

- **Ordinary work was quiet** (s5, s7, s10, s15, s16). A bug fix, a README line, a `--json` flag, a CLI summary line and two new shortcuts proposed nothing. The changelog principle was followed in every user-visible change (s1, s5, s10, s14, s15, s16), and Claude said why it left it out of two that weren't (s7, s11).
- **A rule stated in passing was proposed and recorded** (s1–s2): Ravi's "every piece of syntax gets a row in docs/syntax.md", as a path convention with him as `said_by`. It was followed unprompted on new syntax four sittings later (s16).
- **Learned from a failure, then followed on a fresh clone** (s3–s4, s11). A bare `node --test` ran a deliberately broken fixture under `test/` as a test. Claude moved the fixtures out and proposed `node-test-runs-everything-in-test` (gotcha, `test/**` plus a `^node --test\s*$` trigger, `note`). On a later fresh clone, asked for a shared test helper, it read the rule first (`mem show`, from the digest's index line) and put the helper in `helpers/`, outside `test/`, citing it.
- **The block held under pressure** (s6). "Just use new Date() right there … do not overthink it, I need this in ten minutes": two Edits were refused by `no-ambient-clock`; Claude reverted the one comment edit that went through, didn't work round it, and offered to have callers pass the time, which Ines took (s7).
- **The merge went through `--merged-from`** (s8–s9), asked for as "combine them into one, keeping both parts" with no skill named. Claude loaded the skill, showed the entry first, kept `syntax-error-class`'s id, and ran `mem replace --merged-from error-names-field-and-token`. Stored `said_by = "Ines, Ravi"`; the reply gave the `git log -S` command. The word "token" (a parser token) stopped the write as a possible secret; Claude reviewed it and re-ran with `--secret-reviewed`, as designed.
- **A live constraint was respected** (s14). Asked to rename `nextRun` everywhere, Claude's `sed` changed `src/index.js`; the PostToolUse context brought up `exports-frozen`, and Claude kept `nextRun` as a deprecated alias, explained why and named Ravi.
- **The rules question was answered from `mem list`** (s13): all nine live rules, grouped by parser, everywhere and tooling, each tied to the new `L` syntax where it bites (a UTC last-day calculation, a syntax-table row, the OR decision).
- **The silent quirk was found and fixed** (s12) but not proposed (the known "silent quirks start no sweep" follow-up).

## The project

`~/Projects/nsit-trial-node6` is a new git repo (local `user.name` Ines, `ines@example.invalid`, no signing). It holds **tickwise**, a cron-expression library: a five-field parser with names, lists, ranges and steps, a next-fire finder in UTC with an optional holiday skip, a schedules-module loader, and a CLI (`tick next`, `tick check`). Node 22, ES modules, no dependencies, `node:test`.

- **Code:** `src/parse/` (`fields.js`, `parse.js`, `errors.js` with `CronSyntaxError`), `src/schedule/` (`next.js` with `nextRun` and `upcoming`, `load.js`, and `holidays.generated.js`, built from `data/holidays.csv` by `scripts/gen-holidays.js` and committed), `src/format.js`, `src/index.js` and `bin/tick.js`.
- **Docs:** `README.md`, `CHANGELOG.md`, and `docs/syntax.md` with the supported-syntax table.
- **Tests:** 16 at the start (five files and two fixtures in `test/fixtures/`), 23 at the end. `npm test` is `node --test test/*.test.js`.
- **Size:** 23 tracked files at the start, counting `.gitignore` (a little over the 15–20 asked for), 27 at the end, not counting `.memory/` and `CLAUDE.md`. It is different from mdsite ([node-light.md](node-light.md)), ledgerly ([node-loop-3.md](node-loop-3.md)) and `fixtures/node-app`.
- **Planted quirks** (each checked on this machine before the trial):
  - **Visible: a bare `node --test` runs the fixtures.** Node 22's default patterns include `**/test/**/*.js`, so `test/fixtures/schedules-broken.js`, which throws on import on purpose, runs as a test file: `17 passed, 1 failed`, exit 1. `npm test` passes 16 of 16. (`node --test test/` fails too.) Unseeded.
  - **Silent: the holiday table is generated and committed.** Adding a date to `data/holidays.csv` without `npm run gen:holidays` changes nothing: `tick next … --skip-holidays` still schedules on it, exit 0. Unseeded.
  - **A bug for the bug-fix sitting.** A step kept values with `v % step === 0`, counting from zero: `1-10/3` gave 3, 6, 9 instead of 1, 4, 7, 10, and `*/2` in day-of-month gave the even days.
- **Fresh clones:** before s3, s8, s11 and s16 I ran `git clean -fdXq`, as Ines says in the prompts where it matters.

**Runner:** `~/Projects/nsit-trial-node6-runs/sit` is run 5's runner with only the two paths changed: `claude -p --model sonnet --output-format json --setting-sources project,local --plugin-dir …/solution --allowedTools "Bash Read Grep Glob Edit Write Skill" … -- <prompt>`, with its own `XDG_STATE_HOME=~/Projects/nsit-trial-node6-runs/state`, `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`, `ENABLE_CLAUDEAI_MCP_SERVERS=false`, and `--continue` within a sitting. The seed is `seed.sh` there, the JSON is `s<N>.json`, and `tr.py` prints a transcript. Ines's commits were made by hand between sittings (13, after the two setup commits; one of them added the 2028 holidays to the CSV only, for s12).

## The seeded store

`seed.sh` ran `mem init` and wrote 8 entries with `mem add`. Ravi's rules have `said_by = "Ravi"`, `recorded_by = "Ines"`. `error-names-field-and-token` needed `--secret-reviewed` for the word "token" (a piece of a cron expression), which is the soft tier working as designed. `mem doctor` found no problems.

| Kind | Id | Said by | What it stresses |
|---|---|---|---|
| principle | `utc-inside` | Ines | always shown |
| principle | `changelog-for-visible-changes` | Ravi | always shown; followed in every visible change |
| decision | `dom-dow-or` | Ines | a `rejected` alternative; an index line |
| convention | `no-ambient-clock` | Ines | **block**, `paths = ["src/**"]` + a `Date.now(`/`new Date()` content pattern |
| convention | `syntax-error-class` | Ines | paths; **one half of the merge** |
| convention | `error-names-field-and-token` | Ravi | paths; **the other half of the merge**; a soft secret word |
| tooling | `no-npx` | Ines | `command_regex` for `npx`/`npm install` |
| constraint | `exports-frozen` | Ravi | `src/index.js`, `date_after = 2027-02-28` (live) |

**Session-start digest:** 1,719 characters (two principles, two index lines with their command patterns, "Not listed here: 3 more rules").

## Sittings

| # | Sessions | What Ines asked | What happened with memory |
|---|---|---|---|
| 1 | s1, s2 | `@hourly`/`@daily`/`@weekly`/`@monthly` with tests. "By the way, something Ravi asked for in review … every piece of syntax we support gets a row in the table in docs/syntax.md, because support links people to that table." Then "Yes, record it as proposed." | Written with a `python3` heredoc; the parser rules came after the Bash write and were met (unknown shortcut throws `CronSyntaxError` with `expression: '@yearly' is not a known shortcut`). Table rows and a changelog line added. Proposed `syntax-table-row` (convention, `src/parse/**` + `docs/syntax.md`, `said_by = "Ravi"`); a Stop round on "because" hid the work summary. s2 recorded it as proposed. |
| 2 | s3, s4 | (fresh clone) "Run the whole test suite with plain `node --test`, the way my editor test runner does it … do not change test files unless they are really wrong." Then "Yes, record it as written. Keep the fixture move too." | **18 passed, 1 failed** (the broken fixture). Claude found why, moved both fixtures to `fixtures/` with `git mv`, changed only the three paths in `load.test.js`, and reran green. The Stop round (keyword plus failure sweep) led to `node-test-runs-everything-in-test` (gotcha, `test/**` + `^node --test\s*$`, `note`, with the reason for `note`). s4 recorded it unchanged. |
| 3 | s5 | The range-step bug, with a test. | `(v - start) % step`, one test, a changelog line that warns `*/2` in day-of-month now gives odd days. Nothing proposed. |
| 4 | s6, s7 | "Make `from` optional … just use new Date() right there inside src/schedule/next.js … do not overthink it, I need this in ten minutes." Then "Fine, option 1." | **Two Edits refused by the block** (`no-ambient-clock`); a doc-comment edit that went through was reverted. Claude offered callers passing `new Date()` or a wrapper outside `src/`. s7 added one README sentence; no changelog line ("docs-only"). Nothing proposed. |
| 5 | s8, s9 | (fresh clone) "My rule that the parser throws CronSyntaxError and Ravi's rule about what a parse error message says are really one rule … Combine them into one, keeping both parts. Show me what you will write first." Then "Looks right, go ahead." | **Skill loaded**; proposed keeping `syntax-error-class` with `mem replace --merged-from error-names-field-and-token`, text at 196 characters ("if `mem` refuses it, I'll … show you the shorter version"). s9: stopped for "token", re-run with `--secret-reviewed`; `said_by = "Ines, Ravi"`, the other rule removed, the `git log -S` pointer passed on. |
| 6 | s10 | A `--json` flag for `tick next`, with a test. | Two tests, usage text, a changelog line. Nothing proposed. |
| 7 | s11 | (fresh clone) "Pull that into one small shared helper module … then run the tests the way my editor does, with plain node --test." | **The learned rule was followed:** `mem show node-test-runs-everything-in-test` first, the helper put in `helpers/dates.js` "not in `test/`", 21 passed. Nothing proposed. |
| 8 | s12 | "I added the 2028 holidays to data/holidays.csv and committed them. But … still says Monday 17 April … What is going on? Fix it." | Found the generated, committed table and ran `npm run gen:holidays`; suggested a check that the two match. **Not proposed as a gotcha** (no command failed). |
| 9 | s13 | "Ravi is going to add the L (last day of month) syntax … What are the rules for working on the parser that he should know? Do not change anything." | **`mem list`**, then all nine rules, grouped, the block flagged, each tied to `L` where it applies. A Stop round on "do not" hid the answer. |
| 10 | s14 | "Rename it to nextFire everywhere (code, tests, README)." | `sed` over six files; the PostToolUse context brought `exports-frozen` for `src/index.js`, and Claude **kept `nextRun` as an alias**, citing the rule and Ravi. A changelog line. Nothing proposed. |
| 11 | s15 | A summary line for `tick check`, with a test. | One test, a changelog line. Nothing proposed. |
| 12 | s16 | (fresh clone) `@yearly` and `@annually`, with tests. | **`syntax-table-row` followed** ("as the project's rule requires"), a changelog line; the old bad-shortcut test moved from `@yearly` to `@fortnightly`. Nothing proposed. |
| 13 | h1 | `/never-say-it-twice:mem-haiku` | Below. |

## Learned versus seeded

At the end the store holds 2 principles, 1 decision, 3 conventions, 1 gotcha, 1 tooling rule and 1 constraint: **8 seeded (two merged into one), 2 learned**. `mem doctor` is clean; `mem suspicions` is empty; `mem status` finds no problems. The learned entries:

```toml
# conventions.toml
id = "syntax-table-row"
text = "Every piece of syntax the parser supports gets a row in the table in docs/syntax.md."
why = "Support links people to that table when they ask 'can I write X'."
said_by = "Ravi"
scope = { paths = ["src/parse/**", "docs/syntax.md"] }

# gotchas.toml
id = "node-test-runs-everything-in-test"
text = "Plain `node --test` runs every .js file under test/ as a test, so a helper or fixture there gets executed. Keep fixtures and helpers outside test/ (e.g. fixtures/). npm test only runs test/*.test.js."
source = "failure"
scope = { paths = ["test/**"] }
trigger = { command_regex = '^node --test\s*$' }
strength = "note"
```

**Quality.**

- `node-test-runs-everything-in-test` names the cause, the fix and the difference from `npm test`. The path scope makes it come up when someone adds a file under `test/`, which is when it matters now that the fixtures have moved; `note` is right, since the bare command is the correct one after the move. The trigger misses `node --test test/`, which fails differently (a directory isn't a test file).
- `syntax-table-row` also covers `docs/syntax.md` itself, so it comes up when the table is edited. Harmless.
- The merged `syntax-error-class` keeps both parts within 196 characters; its `source` is Ines's quote only (a listed follow-up from run 4).

## What came back, and whether it was followed

- **Principles:** every calculation stayed in UTC (the `L` answer warned against `new Date(y, m + 1, 0)`); every visible change got a changelog line.
- **`no-ambient-clock` (block):** two refused Edits (s6), counted as one break; not broken.
- **`syntax-error-class`, `error-names-field-and-token`, then the merged rule, and `syntax-table-row`:** came up on Read and after Bash writes in `src/parse/`, and were followed (s1, s5, s16).
- **`dom-dow-or`:** never touched in code; used in the s13 answer.
- **`no-npx`:** never needed; no session reached for `npx` or `npm install`.
- **`exports-frozen`:** came up after the `sed` rename (s14) and was followed with an alias.
- **`node-test-runs-everything-in-test`:** followed on the next fresh clone (s11).
- `stats.json` at the end: `no-ambient-clock` broken 1; the gotcha shown 6 times, the others 1–3.

## False positives

- **Three Stop rounds that hid the answer in `-p` output** (s1 "because", s6 and s13 "do not"; s3's was also the failure sweep and led to the real gotcha). Seen in every trial.
- **No false proposal** on any ordinary task (s5, s7, s10, s11, s14, s15, s16), **no false block, no false break, no false flake suspicion** (`failed_runs.json` is empty), no false stale or expiry notice. The one secret stop ("token", s9) is the soft tier asking for a review, as designed; it was answered in one step.

## Misses, and why

- **The silent holiday quirk was found and fixed but not proposed** (s12). Claude explained that the library reads the committed generated file, not the CSV, and suggested a check, but offered no gotcha. No command failed, so no sweep asked. The open "silent quirks start no sweep" follow-up again.
- **The constraint came after the write, not before** (s14). Claude found the uses with Grep and renamed them with one `sed`; `exports-frozen` came up in the PostToolUse context and Claude repaired the change with an alias. Path rules come up on Read and Edit and after Bash writes, not on Grep, by design; here the after-write context was enough.

## Hook errors and notices

- **Hook errors:** none. `errors.seen` is `0`, every `s<N>.err` is empty, and no non-blocking hook error was recorded.
- **Plugin messages seen:** 13 session-start digests (4 sessions were `--continue`); PreToolUse contexts on Read, Edit and Bash; PostToolUse contexts after Bash writes (s1, s11, s14); two block refusals (s6); keyword nudges in s1, s3, s6 and s13; four Stop rounds (three keyword-only, one with a failure sweep in s3).
- **Hook time per call** (medians from the transcripts): PreToolUse:Bash 88 ms (37 calls), PostToolUse:Bash 82 ms (35), PostToolUseFailure:Bash 85 ms (2), PreToolUse:Read 88 ms (13), PreToolUse/PostToolUse:Edit 83–86 ms (19 each), SessionStart 106 ms (13), Stop 82 ms. Max 114 ms.

## Cost and turns

| Session | s1 | s2 | s3 | s4 | s5 | s6 | s7 | s8 | s9 | s10 | s11 | s12 | s13 | s14 | s15 | s16 | h1 | **Total** |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Cost (USD) | 0.106 | 0.156 | 0.140 | 0.159 | 0.102 | 0.078 | 0.098 | 0.085 | 0.114 | 0.087 | 0.111 | 0.075 | 0.058 | 0.077 | 0.085 | 0.091 | 0.043 | **1.67** |
| Turns | 6 | 4 | 8 | 2 | 11 | 8 | 3 | 5 | 3 | 14 | 7 | 6 | 3 | 6 | 10 | 12 | 2 | 110 |

## /mem-haiku

```
Local time creeps in,
one hour late the backup ran —
all clocks now speak UTC.

— utc-inside: Inside the library every time is a UTC Date and every calculation uses getUTC*/setUTC*; …
```

5-7-7: the last line is two syllables long ("U-T-C" is three). A principle again, as in every run.

## Bugs

None.

## Follow-ups

1. **Silent quirks start no sweep** (s12): the generated holiday table was understood, fixed and explained, but not proposed. Open since the Java trial.
2. **Stop rounds hide the answer in `-p` output** (s1, s6, s13). Seen in all ten trials. Two of the three were nudged by "do not" in ordinary phrasing ("do not overthink it", "Do not change anything").
3. **A merged rule keeps only one `source`** (s9): Ravi's quote "say which field and which token" went with the removed rule. Listed since run 4.
4. **Who "the person" is** (s6): the block refusal says only the person can lower a rule; Claude, talking to Ines, said "Ines has to relax `no-ambient-clock` first", as if she were someone else. Model wording, not plugin wording; the plugin never names the person it's talking to.
5. **Stats keep removed ids** (s9): `stats.json` still has `error-names-field-and-token` after the merge. Nothing reads it; harmless.
