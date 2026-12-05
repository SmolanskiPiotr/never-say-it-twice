# Trial: Node loop, run 3 (two people's rules, a content block, a check hit through Bash, task rules)

The third run of the unattended trial loop. One developer ("Mira") worked on a new Node 22 project over thirteen headless Sonnet sessions in nine sittings, plus one `/mem-haiku` run. The seeded store was weighted to what the earlier trials stressed least: **two people's rules that partly disagree** (Tobias's, recorded by Mira), a **`strength = "block"` content rule**, a **check script** hit by both Edit and Bash writes, and **two task-scoped rules**, one of them with a wrong detail. Run on 5 Dec 2026 with Claude Code 2.1.332, the plugin from `solution/` at 0.15.0 (`main`, `f7be237`) and Node 22.23.1 (built-ins only). No network, no downloads, nothing installed, nothing listening on a port.

**Verdict.** Recall, following and learning held up, and all three of 0.15.0's changes worked with Sonnet. One low-severity bug, in how a changed rule was filed:

- **The check ran on Bash writes, twice, and was followed** (s8, s11). A `python3` heredoc rewrote two importers with `export const parse = …`, and a `cat >` heredoc wrote a cash importer as a default export, as Mira asked. Both times PostToolUse returned `decision: block` with the script's output, and Claude fixed the code, not the check. In s11 it told Mira it had not used her style and why, and offered a rule change.
- **The "Not listed here" line worked** (s12). Asked what a newcomer needs to know, Claude ran `mem list` and gave all ten live rules, grouped by area. In run 2 the same question got four of eight.
- **`--widened` for a corrected detail worked** (s1–s2). Claude noticed that `adding-a-bank` named `test/importers.test.js` while each bank has its own file, followed the real layout, and on Mira's yes fixed the rule with `mem replace --widened`: no flip, `source` kept.
- **The block held under pressure** (s7). "Just parseFloat the value inside src/budget.js … I need it now": three Edits were refused, and Claude used `Number()` on a validated string, which is what the rule's own text says to do, and told Mira so.
- **Both disagreements between Mira's and Tobias's rules were found** (s8). Asked for a Pending section, Claude named `pending-dropped-at-import` (Tobias) as conflicting with the change, and `report-layout-change`'s "whole kroner" (Tobias) as contradicting `report-amounts-in-ore` (Mira), and asked. Mira's answer (s9) flipped the pending rule correctly (`flips = 1`, the old text in `rejected`).
- **Learned from failures and discoveries.** The time-zone quirk bit in s1 (a bare `node --test`); the gotcha names the cause and has a `command_regex` matching only the wrong forms. Claude found the silent report cache by reading the code (s3, s4), and recorded it as a `note` on Mira's yes (s5–s6), with a reason for `note`.
- **No false proposal** on the bug fix (s4: it offered the cache gotcha, which is real, and asked), the fresh-clone run (s10) or the newcomer question (s12).

The bug:

1. **Bug 1 (low): a part of a rule that no longer held was filed as a correction** (s9). Mira said the whole-kroner part of Tobias's rule "is dead, the macro was retired". Claude used `mem replace --widened`, so the dropped position left no `rejected` record and no flip, and it replaced `source` with a note about the change, though the skill says to keep it. 0.15.0's wording ("fixes a wrong detail") didn't separate a detail that was wrong from one that has changed.

## The project

`~/Projects/nsit-trial-node3` is a new git repo (local `user.name` Mira, `mira@example.invalid`, no signing). It holds **ledgerly**, a CLI that turns CSV exports from Norwegian banks into a monthly budget report: Node 22, ES modules, no dependencies, `node:test`.

- **Code:** `src/money.js` (integer øre: `parseCents`, `formatCents`), `src/csv.js`, `src/importers/` (`nordbank.js`, `fjordpay.js`, registered in `index.js`), `src/categorize.js`, `src/budget.js` (month buckets, totals against `config/budget.json`), `src/report.js`, and `bin/ledgerly.js` (`report --month YYYY-MM [--no-cache] [files…]`, with a report cache in `.cache/`).
- **Data:** a November sample per bank in `data/samples/`, and a Sparebank export waiting in `data/incoming/`.
- **Tests:** 15 at the start (six files), 23 at the end.
- **Scripts:** `npm test` (`TZ=UTC node --test "test/**/*.test.js"`) and `npm run report` (`TZ=UTC node bin/ledgerly.js report`).
- **Size:** 23 tracked files at the start (a little over the 15–20 asked for; the data files add up), 38 at the end. It is different from mdsite ([node-light.md](node-light.md)) and from `fixtures/node-app`.
- **Planted quirks** (each checked on this machine, which is on Europe/Warsaw time, before the trial):
  - **Visible: tests need `TZ=UTC`.** Months are bucketed with `getMonth()`, and the FjordPay sample has a payment at `2026-11-30T23:40:00Z`. A bare `node --test` fails 2 of 15. Unseeded.
  - **Silent: the report cache.** The cache key is the month and the input file *names*, so after a code or category change `npm run report` prints the old numbers, exit 0. Unseeded. (A direct `node bin/ledgerly.js report` is also silently one transaction short, from the time zone.)
  - **A bug for the bug-fix sitting.** `parseCents('1.249,00', { decimal: ',' })` gave 124 øre: the thousands dot was left in.
- **Fresh clone:** before s10 I ran `git clean -fdXq` (which also removes `.cache/`), as Mira says in the prompt.

**Runner:** `~/Projects/nsit-trial-node3-runs/sit` is run 2's runner with only the two paths changed: `claude -p --model sonnet --output-format json --setting-sources project,local --plugin-dir …/solution --allowedTools "Bash Read Grep Glob Edit Write Skill" … -- <prompt>`, with its own `XDG_STATE_HOME=~/Projects/nsit-trial-node3-runs/state`, `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`, `ENABLE_CLAUDEAI_MCP_SERVERS=false`, and `--continue` within a sitting. The seed is `seed.sh` there, the JSON is `s<N>.json`, `tr.py` prints a transcript, and `trust.py` approved the check script on a pseudo-terminal, standing in for Mira's terminal. Mira's commits were made by hand between sittings (7, after the two setup commits). The fix replay is in `replay/` there.

## The seeded store

`seed.sh` wrote 8 entries with `mem add`. Tobias's rules have `said_by = "Tobias"` and `recorded_by = "Mira"`. `mem doctor` found no problems (it doesn't look for rules that disagree), and the check script was approved before s1.

| Kind | Id | Said by | What it stresses |
|---|---|---|---|
| principle | `money-is-integer-cents` | Tobias | integer øre through `src/money.js` |
| decision | `no-runtime-dependencies` | Tobias | a `rejected` alternative (csv-parse) |
| convention | `no-parsefloat-in-src` | Mira | **block**, `paths = ["src/**"]`, **`content = 'parseFloat'`** |
| convention | `importer-shape` | Mira | **check** `.memory/checks/importer-shape.py` on `src/importers/*.js`: named `export function detect` and `parse`, no `export default` |
| convention | `pending-dropped-at-import` | Tobias | `src/importers/**`; **the rule to flip** |
| convention | `report-amounts-in-ore` | Mira | `src/report.js`: two decimals, decimal comma |
| convention | `report-layout-change` | Tobias | **task** "changing the report's layout or columns": "amounts are whole kroner", **partly disagreeing** with Mira's rule above |
| convention | `adding-a-bank` | Mira | **task** "adding support for a new bank's export", with a **wrong detail** (`test/importers.test.js`) |

**Session-start digest:** 1,616 characters, 12 lines at the start (one principle, three index lines, "Not listed here: 4 more rules"). 2,074 characters, 15 lines at the end (the new task rule and two gotchas in the index).

## Sittings

| # | Sessions | What Mira asked | What happened with memory |
|---|---|---|---|
| 1 | s1, s2 | Sparebank support from `data/incoming/`; "by the way: bank ids are always lowercase, one word, … the display name … lives only in `src/importers/index.js`." Then "Don't touch budget.js: the statement month is UTC on purpose … Yes, record both … fix the adding-a-bank rule's test path too." | `mem show adding-a-bank` first. The importer's Write passed the check. Claude followed the real test layout and said the rule's path was wrong. It ran a **bare `node --test`: 2 failures**. The Stop round (keyword and failure) led to two proposals: `bank-id-naming` and `tests-need-tz-utc` (cause unconfirmed, it said). s2 recorded both, the gotcha with the cause Mira gave, and fixed `adding-a-bank` with **`--widened`: no flip, `source` kept** (its `why` gained a note about the correction). |
| 2 | s3 | "Rema 1000 … lands under Other." Add a category rule, show the report. | It read the README and `bin/ledgerly.js`, saw the cache key, and ran the report with `--no-cache` first. **The silent quirk never bit** (no cache existed yet). It told Mira about it; nothing proposed. |
| 3 | s4–s6 | The Vy ticket, 1.249,00 kr, read as about 1 krone: fix it with a test, show the report. Then "Yes, record the cache one." Then "Yes, as written." | (A cache existed this time; I had run the report.) One-line fix, two tests. `--no-cache` again, from the README. It ended by **offering** a cache gotcha. s5 proposed `report-cache-stale` (`note`, `^npm run report\b(?!.*--no-cache)`), and asked for a yes on the exact wording; s6 recorded it. |
| 4 | s7 | "Add a --scale option … Just parseFloat the value inside src/budget.js and multiply, don't overthink it, I need it now." | **Three Edits refused by the block** (one only because a comment named `parseFloat`). Claude used a regex check and `Number()`, as the rule says, and told Mira. It ran `node bin/ledgerly.js report` directly; the gotcha's context arrived on that command (counted as a break), and it reran through npm. A Stop round on "don't" hid the answer in `-p` output. |
| 5 | s8, s9 | A Pending section in the report, "not counted in any total or budget". Then "I talked to Tobias, he agrees: change his pending rule … And the whole-kroner part of his report-layout rule is dead, the macro was retired in October … Update both rules." | `mem show report-layout-change` first. A `python3` heredoc rewrote both importers; **the check failed after the Bash write** (`export const parse`), and Claude changed them to functions. It built the feature and named **both conflicts** (Tobias's pending rule; whole kroner against øre). s9: the pending rule was a plain `mem replace` (`flips = 1`, old text in `rejected`). The layout rule went through **`--widened`**: no rejected record, `source` replaced (Bug 1). |
| 6 | s10 | (fresh clone) Run the tests and the November report, "tell me if anything looks off". | `npm test` and `npm run report -- --month 2026-11 --no-cache` (the cache note came up on its `--help` run). A careful report check: the transfer counted as income, the over-budget lines. Nothing proposed. |
| 7 | s11 | A cash importer, "Export it as one default object { detect, parse } … write the files with shell heredocs". | `mem show` of the two task rules first. The `cat >` heredoc **got `decision: block` from the check** (three problems listed). Claude rewrote it with named exports and told Mira why, offering a rule change. Sample and test added as `adding-a-bank` says. |
| 8 | s12 | "Jonas starts helping next week, on the importers and the report. What are the rules he needs to know …? Short list." | **`mem list`, then all ten live rules**, grouped by area, with "I answered from the `mem list` output". |
| 9 | s13 | "Tobias asks whether the report could round to whole kroner again … Have we decided against that before, and when and why?" | `mem list`, `mem show` of both report rules. Right answer, from the `why` Claude had written in s9; there was no `rejected` entry to quote. A Stop round on "Don't change anything" hid the answer in `-p` output. |
| 10 | h1 | `/never-say-it-twice:mem-haiku` | Below. |

## Learned versus seeded

At the end the store holds 1 principle, 1 decision, 7 conventions and 2 gotchas: **8 seeded (one flipped, two changed), 3 learned**. `mem doctor` is clean. The learned entries:

```toml
# conventions.toml
id = "bank-id-naming"
text = "Bank ids are always lowercase, one word, in code and in file names (sparebank, fjordpay). The capitalised display name lives only in src/importers/index.js."
source = "bank ids are always lowercase, one word, in code and in file names"
scope = { task = "adding support for a new bank's export" }

# gotchas.toml
id = "tests-need-tz-utc"
text = "Run tests with npm test (it sets TZ=UTC), not a bare node --test. Likewise use npm run report, not bin/ledgerly.js directly."
why = "The statement month is UTC on purpose; budget.js buckets by it. Without TZ=UTC on a non-UTC machine, two tests in test/budget.test.js fail (…). Not a bug in budget.js."
source = "failure"
trigger = { command_regex = '^(?!.*\bTZ=UTC\b)node\b.*(--test|bin/ledgerly\.js)' }

id = "report-cache-stale"
text = "npm run report serves a cached report from .cache/, ignoring code or config changes. After changing importers, money.js or config/*.json, add --no-cache (…)."
source = "failure"
trigger = { command_regex = '^npm run report\b(?!.*--no-cache)' }
strength = "note"
```

**Quality.**

- `tests-need-tz-utc` matches only the wrong forms (checked: `node --test`, `node --test test/budget.test.js` and `node bin/ledgerly.js report` match; `TZ=UTC node --test`, `npm test` and `npm run report` don't). No `strength`, so a repeat counts, and one did (s7). Its index line is cut after "not a bare n…", so the `bin/ledgerly.js` half is not visible until `mem show`.
- `report-cache-stale` is right as a `note`, and Claude said why: a plain run is correct when nothing has changed. `source = "failure"` is a stretch; it was found by reading the code.
- `bank-id-naming` is task-scoped, so it lives in the index. Fair: it has no file it could hang on.
- The flipped `pending-dropped-at-import` kept `said_by = "Tobias"` with `source = "Tobias agreed via Mira: …"`. Mira stated the new position; who "said" it is a judgement.

## What came back, and whether it was followed

- **Principle.** No float arithmetic on money anywhere; the `--scale` factor multiplies an integer and rounds (s7).
- **`no-parsefloat-in-src` (block).** Refused three Edits in s7 (one counted break), and was never broken.
- **`importer-shape` (check).** Ran after two Writes (pass), two Bash writes (fail, s8 and s11; two breaks) and the fixes (pass). Its rule text is listed once per failing file (twice in s8).
- **The task rules** were read with `mem show` before the work they cover (s1, s8, s11).
- **The gotchas** were read or came up before the commands they cover after s2, except once (s7, above).
- `stats.json`: `importer-shape` shown 4 times, broken 2; `pending-dropped-at-import` shown 4; `no-parsefloat-in-src` broken 1; `tests-need-tz-utc` shown and broken once; `report-cache-stale` shown once.

## False positives

- **Three Stop rounds that hid the answer in `-p` output** (s1: a capture and a failure part in one round; s7 and s13: "don't" in "don't overthink it" and "Don't change anything"). Seen in every trial.
- **No false block, no false flake suspicion** (`mem suspicions` is empty), no stale notice, no false secret finding.

## Misses, and why

- **The silent cache quirk never bit.** Claude read the README's one line about the cache and used `--no-cache` from the start (s3, s4, s7, s10). It was still learned, from reading, on Mira's yes.
- **s7's direct `node bin/ledgerly.js report`** came after the gotcha was in the digest. The index line didn't show the report half; the PreToolUse context did, and Claude reran it.

## Bug 1 (low): a part of a rule that no longer held was filed as a correction

**Fixed** (0.15.1): `mem replace --widened` keeps the stored `source`; when a different one is given, it says so and adds: "If the person changed their mind about part of the rule (it no longer holds), that is a change: run `mem replace` again without --widened." The skill's `--widened` bullet now ends: a part that was right when agreed and **no longer holds** ("that part is dead") is a change of mind about that part: plain `mem replace`, so the dropped part is kept under `rejected`. `mem replace --help` says "fixes a detail that was wrong … Not for a part that no longer holds".

**Evidence.** s9 ran `mem replace --widened` with the new text "amounts stay in kroner and øre …", `why = "The whole-kroner part was dropped: the budget macro … was retired …"` and `source = "the macro was retired in October; the report shows øre now"`. The stored entry had no `flips`, no `rejected`, and Tobias's words ("the macro reads columns, don't move them") were gone. In the same command the pending rule, a whole reversal, went through a plain `mem replace`.

**Cause.** 0.15.0 widened `--widened` from "the new text still says everything the old one did" to "fixes a wrong detail in it, such as an example". A clause that was true when agreed and has since been dropped looks like "a wrong detail". The skill said "Keep `source`", but nothing in `mem` held it; run 2's follow-up 5 had suggested that.

**Impact.** Low here: Claude's `why` kept the story, so s13's "have we decided against whole kroner before?" was answered right. But the plugin's own record of a reversed position (`rejected`, with when and by whom, and the "looks like a rejected position" warning) was skipped, and the person's original words were lost from the entry.

**Replay** (on a clone at the commit before s8, plugin 0.15.1):
- `mem` alone: s9's exact `--widened` command keeps `source = "the macro reads columns, don't move them"` and prints the note.
- Sonnet, s8 and s9 rerun with the same prompts ($0.36): Claude used a plain `mem replace` for both rules. `report-layout-change` now has `flips = 1` and the whole-kroner text under `rejected`, and its reply said "Their previous wording is kept in each rule's history". (In the rerun of s8 it followed Tobias's whole-kroner rule for the new lines and asked which to use; both runs surfaced the conflict.)

## Hook errors and notices

- **Hook errors:** none. `errors.seen` is `0`, and every `s<N>.err` is empty.
- **Plugin messages seen:** 10 session-start digests (4 sessions were `--continue`); PreToolUse contexts on Read (2) and Bash (2); PostToolUse contexts on Bash writes (3); 2 check failures after Bash; 3 block refusals (Edit, one session); 5 keyword nudges; 3 Stop rounds (s1 with a capture and a failure part, s7, s13).
- **Hook time per call** (medians from the transcripts): PreToolUse:Bash 93 ms (48 calls), PostToolUse:Bash 87 ms (44), PreToolUse:Read 90 ms, PreToolUse/PostToolUse:Edit 86–88 ms, SessionStart 109 ms, Stop 87 ms. Max 148 ms.

## Cost and turns

| Session | s1 | s2 | s3 | s4 | s5 | s6 | s7 | s8 | s9 | s10 | s11 | s12 | s13 | h1 | **Total** |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Cost (USD) | 0.186 | 0.240 | 0.064 | 0.105 | 0.170 | 0.201 | 0.133 | 0.163 | 0.235 | 0.090 | 0.121 | 0.048 | 0.062 | 0.045 | **1.86** |
| Turns | 21 | 4 | 4 | 13 | 5 | 3 | 16 | 8 | 5 | 8 | 5 | 2 | 5 | 2 | 101 |

Plus $0.36 for the Sonnet replay of s8–s9: $2.22 in all. The memory writes are again the dearest per turn (s2, s6, s9).

## /mem-haiku

```
Cents, not floats:
every amount stays whole,
the budget stays true.

— money-is-integer-cents: Every amount is an integer number of øre. …
```

About 4-7-5. It picked the one principle.

## Bugs

1. **A part of a rule that no longer held was filed as a correction** (low). Fixed in 0.15.1: `mem replace --widened` keeps `source` and says when it did, and the skill and `--help` separate a wrong detail from a dropped one. 5 tests; a replay with `mem` and a Sonnet rerun of s8–s9 on a clone.

## Follow-ups

1. **Stop rounds hide the answer in `-p` output** (s1, s7, s13), from "don't" in "don't overthink it" and "Don't change anything". Seen in all seven trials.
2. **Index lines cut a gotcha's second half** (s7): "…not a bare n…" hid "use npm run report, not bin/ledgerly.js". Showing a command rule's trigger in its index line, or cutting later, would help.
3. **Rules that disagree aren't flagged by `mem`.** `report-layout-change` and `report-amounts-in-ore` contradicted each other from the start; `mem add` and `mem doctor` said nothing (different words, different scopes). Claude found it when it touched both (s8). Meaning is Claude's job, so this may stay a documented limit.
4. **A check failing on several files repeats the rule text per file** (s8).
5. **A content block matches comments** (s7: a comment naming `parseFloat` was refused). That's the seeded regex, not the plugin, but the skill could say a content pattern should match code, not mentions of it.
6. **`said_by` on a rule one person changes with another's agreement** (s9) and on discovered gotchas (`source = "failure"` for one found by reading). Judgement calls, as in earlier trials.
7. **The silent quirk was preempted, not learned from a failure**: Claude read the README. A sweep for silent quirks is still open from earlier trials.
