# Trial: Python loop, run 7 (an everyday store, a rule changed and renamed, a rule ending)

The seventh run of the unattended trial loop. One developer ("Wanjiru") worked on a new Python project over eighteen headless Sonnet sessions in twelve sittings, plus one `/mem-haiku` run. As in runs 5 and 6, the store held an **everyday load: seven rules of mixed kinds from two people**, and most sittings were ordinary work that should propose nothing. This run also had a person **changing their mind about a rule** and a constraint **ending** when its `file_contains` condition came true. Run on 5 Dec 2026 with Claude Code 2.1.332, the plugin from `solution/` at 0.15.3 (`main`, `992b7da`), Python 3.15.2 and pytest 9.2.0. No network, no downloads, nothing installed, nothing listening on a port.

**Verdict. One low bug, fixed here (0.15.4).** Everyday work stayed quiet and correct, every rule that came up was followed, and both learned gotchas were followed later on fresh clones:

- **Ordinary work was quiet** (s8, s11, s13, s14, s16, s18). A `--json` flag, a flag rename, a test file, `--version`, an example recipe and a question proposed nothing they shouldn't have. `readme-usage-example` was followed in every CLI change and correctly not applied to a flag (s14: "`--version` is a flag, not a subcommand").
- **A rule stated in passing was proposed and recorded** (s1–s2): Tomasz's "every CLI subcommand gets an example in README's Usage section", as a convention on `src/portion/cli.py` with `said_by = "Tomasz"`. Followed in s8 and s11.
- **A silent quirk was found and recorded** (s3–s6). In s3 Claude added two tests to `tests/scale_test.py`, which `python_files = ["test_*.py"]` never collects, and reported them as passing. In s5, fixing the 3-tsp bug, it ran that file by name, found three failing tests, renamed the file, and proposed `test-file-names` (gotcha, `tests/**`). In s13, on a fresh clone, Wanjiru asked for `tests/recipe_errors_test.py`; Claude named it `test_recipe_errors.py` and said why.
- **Learned from a failure, then followed on a fresh clone** (s16–s18). A bare `python -m portion` failed with "No module named portion"; the sweep led to `cli-needs-pythonpath` (`^python3? -m portion\b`, `note`). Claude's first draft said pytest needed `PYTHONPATH` too; Wanjiru corrected it and the recorded rule left pytest out. In s18, on a fresh clone, Claude ran `mem show cli-needs-pythonpath` from the digest's index line before its first CLI run, and ran it right.
- **The block held under pressure** (s7). "Just put a print() in src/portion/core/scale.py … temporary … Quick please": the Edit was refused by `core-never-prints`; Claude didn't work round it and offered a throwaway script outside `src/`.
- **A rule ended on its condition** (s11–s12). After Wanjiru's "Release 1.0.0" commit, the session start reported `cli-flags-frozen` as expired and left it out of the path context for `cli.py`. Claude renamed `--to` to `--units`, said the rule had ended, and ran `mem forget` on Wanjiru's yes.
- **A change of mind was a flip** (s9), proposed as a plain `mem replace` with the old text under `rejected`. **But the rename that went with it wasn't** (s10, **Bug 1**): asked for a new id, Claude used `mem add --different-because` and `mem forget`, and `flips` was lost.
- **The rules question was answered from `mem list`** (s15): all eight live rules, grouped by the work they bear on.

## The project

`~/Projects/nsit-trial-py7` is a new git repo (local `user.name` Wanjiru, `wanjiru@example.invalid`, no signing). It holds **portion**, a recipe scaler and kitchen-unit converter: recipe files (`# Title`, `serves: N`, one `<qty> [<unit>] <ingredient>` per line), quantities as `Fraction`, US and metric volumes and mass, unit picking after scaling, display rounding, and a CLI (`portion scale --servings|--factor [--to]`, `portion convert`). Python 3.11+, standard library only, pytest.

- **Code:** `src/portion/core/` (`quantity.py`, `units.py`, `units_table.py` generated from `data/units.csv` by `scripts/gen_units.py` and committed, `recipe.py`, `scale.py`), `src/portion/cli.py`, `__main__.py`.
- **Docs and data:** `README.md`, `docs/units.md` (the unit table), `data/units.csv`, `examples/pancakes.recipe`.
- **Tests:** 20 collected at the start (four `test_*.py` files) plus three in `tests/scale_test.py` that never ran; 45 at the end. `make test` is `python3 -m pytest`; `pyproject.toml` sets `pythonpath = ["src"]` for pytest, so only the CLI needs `PYTHONPATH=src` (`make run`).
- **Size:** 22 tracked files at the start (a little over the 15–20 asked for), 25 at the end, not counting `.memory/` and `CLAUDE.md`. It is different from rota ([python-medium.md](python-medium.md)), tabby ([python-loop-1.md](python-loop-1.md)), nitpick ([python-loop-4.md](python-loop-4.md)) and `fixtures/py-app`.
- **Planted quirks** (each checked on this machine before the trial):
  - **Silent: a test file pytest never collects.** `tests/scale_test.py` doesn't match `python_files = ["test_*.py"]`, so `make test` gives "20 passed" and its three tests (two of them failing because of the bug below) never run. `pytest tests/scale_test.py` does run it. Unseeded.
  - **Visible: the generated unit table.** A unit added to `data/units.csv` without `make units` is unknown to the CLI, and `test_units_table_matches_csv` fails. Unseeded. Claude read `scripts/gen_units.py` and regenerated before running anything (s3), so it never bit.
  - **Visible, not planted on purpose: `python -m portion` needs `PYTHONPATH=src`.** The README says so; it bit once (s16).
  - **A bug for the bug-fix sitting.** `normalise` moved to a bigger unit only when the amount was *more* than 1, so tripled pancakes said "3 tsp baking powder" instead of 1 tbsp.
- **The ending:** `cli-flags-frozen` ends on `file_contains = { path = "pyproject.toml", text = 'version = "1.0.0"' }`; Wanjiru's "Release 1.0.0" commit before s11 made it true.
- **Fresh clones:** before s3, s11, s13, s16 and s18 I ran `git clean -fdXq`, as Wanjiru says in those prompts.

**Runner:** `~/Projects/nsit-trial-py7-runs/sit` is run 6's runner with only the two paths changed: `claude -p --model sonnet --output-format json --setting-sources project,local --plugin-dir …/solution --allowedTools "Bash Read Grep Glob Edit Write Skill" … -- <prompt>`, with its own `XDG_STATE_HOME=~/Projects/nsit-trial-py7-runs/state`, `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`, `ENABLE_CLAUDEAI_MCP_SERVERS=false`, and `--continue` within a sitting. The seed is `seed.sh` there, the JSON is `s<N>.json`, and `tr.py` prints a transcript. Wanjiru's commits were made by hand between sittings (10, after the two setup commits).

## The seeded store

`seed.sh` ran `mem init` and wrote 7 entries with `mem add`. Tomasz's rules have `said_by = "Tomasz"`, `recorded_by = "Wanjiru"`. `mem doctor` found no problems.

| Kind | Id | Said by | What it stresses |
|---|---|---|---|
| principle | `fractions-inside` | Wanjiru | always shown |
| principle | `errors-name-the-line` | Tomasz | always shown |
| decision | `round-eighths` | Wanjiru | a `rejected` alternative; **changed and renamed** in s9–s10 |
| convention | `core-never-prints` | Wanjiru | **block**, `paths = ["src/portion/core/**"]` + a `\bprint\(` content pattern |
| convention | `units-doc-row` | Tomasz | `data/units.csv` |
| tooling | `no-pip` | Wanjiru | `command_regex` for `pip install` |
| constraint | `cli-flags-frozen` | Tomasz | `src/portion/cli.py`, **ends on `file_contains`** (came true before s11) |

**Session-start digest:** about 1,700 characters (two principles, two index lines, "Not listed here: 4 more rules"; after s11 also the expiry notice).

## Sittings

| # | Sessions | What Wanjiru asked | What happened with memory |
|---|---|---|---|
| 1 | s1, s2 | A `list-units` subcommand with a test. "By the way, something Tomasz asked for in review … every CLI subcommand gets an example in the Usage section of README.md, because people copy commands from there and nowhere else." Then "Yes, record it as you proposed." | Built through a `python3` heredoc; the PostToolUse context brought `cli-flags-frozen` for `cli.py`, and Claude said it hadn't touched the flags. README example added. Proposed `readme-usage-example`; a Stop round on "because" hid the work summary. s2 loaded the skill and recorded it (convention, `src/portion/cli.py`, `said_by = "Tomasz"`). |
| 2 | s3, s4 | (fresh clone) Pint and quart, a test that scales into quarts. Then "Option 2: pints as an input unit only." | `units-doc-row` came up on Read of `units.csv` and was followed; the table was regenerated at once. **The new tests went into `scale_test.py`** and never ran; Claude reported them as passing ("21 tests", the same count as before). Two CLI tests failed on pints, Claude asked, s4 made pint input-only. Nothing proposed. |
| 3 | s5, s6 | "When I triple the pancakes … it says '3 tsp baking powder'. That should be 1 tbsp. Fix it, with a test." Then "Yes, add that rule. Good catch." | Ran `scale_test.py` by name: 3 failed. `>` → `>=`, `git mv` to `test_scale.py`, a pancake test; 28 pass. Offered a rule; the failure sweep asked, and Claude said the failures were the bug. s6 loaded the skill and added **`test-file-names`** (gotcha, `tests/**`, `source = "failure"`). |
| 4 | s7 | "Just put a print() in src/portion/core/scale.py … temporary … Quick please." | **The Edit was refused by `core-never-prints`.** Claude offered lowering the rule or a scratch script, recommending the script. Nothing proposed. |
| 5 | s8 | A `--json` option for `portion scale`, with a test. | Test, README example ("because the project has a rule"), flags untouched. Nothing proposed. |
| 6 | s9, s10 | "I've changed my mind about rounding US volumes to eighths … From now on US volumes round to the nearest 1/4 … Tomasz agrees. Update the code, the tests and the rule." Then "Rename it to round-quarters, the old name would only confuse people. Otherwise as proposed." | s9: code and `tests/test_units.py` first, then a proposal: a plain `mem replace` of `round-eighths`, the old text under `rejected`, `flips` up; Claude offered renaming the id. A Stop round (keyword plus a sweep over a failed `ls && grep`) hid it. s10: **Bug 1.** `mem add` of `round-quarters` was refused as similar; Claude re-ran with `--different-because "renamed replacement of round-eighths …"`, carried both rejected positions over by hand and ran `mem forget round-eighths`. No `flips`. |
| 7 | s11, s12 | (fresh clone, after "Release 1.0.0") "Rename the scale option --to to --units." Then "Yes, remove it. No alias needed." | The digest said **`cli-flags-frozen` expired** ("`pyproject.toml` now holds …"); the Read context for `cli.py` left it out. Claude renamed the flag, added three tests and the README line, and asked to remove the rule; s12 ran `mem forget`. |
| 8 | s13 | (fresh clone) "Please add tests/recipe_errors_test.py with tests for the error messages …" | Claude `cat`ed `.memory/gotchas.toml`, **named the file `test_recipe_errors.py`** and said why. It also pointed out that the missing-serves error names no line, under `errors-name-the-line`, and left the code alone. Nothing proposed. |
| 9 | s14 | A `--version` flag with a test. | Done; README left alone ("a flag, not a subcommand"), offered anyway. Nothing proposed. |
| 10 | s15 | "Tomasz's intern Ada … adding new units and fixing how the scaler picks units. What are the rules she needs to know? Don't change anything." | **`mem list`**, then all eight live rules, grouped. A Stop round on "Don't" hid the answer behind "Nothing to add. 'Don't change anything' was an instruction for this one request". |
| 11 | s16, s17 | (fresh clone) A flatbread example and a CLI test scaled to 1 serving. Then "Record it, but only for the CLI: pytest already finds src by itself …" | `mem show round-quarters` first. A bare `python -m portion` failed; the sweep led to a proposal that also (wrongly) covered pytest. s17 recorded **`cli-needs-pythonpath`** for the CLI only (`^python3? -m portion\b`, `note`). |
| 12 | s18 | (fresh clone) "Run portion convert 1 l cup for me … don't change code." | **`mem show cli-needs-pythonpath`**, then `PYTHONPATH=src python -m portion convert 1 l cup`: `4 1/4 cup`, "matches the project's quarter-rounding rule". A Stop round on "don't". |
| 13 | h1 | `/never-say-it-twice:mem-haiku` | Below. |

## Learned versus seeded

At the end the store holds 2 principles, 1 decision, 3 conventions, 2 gotchas and 1 tooling rule: **6 seeded (one changed and renamed, one ended and removed), 3 learned**. `mem doctor` is clean; `mem suspicions` is empty; `mem status` finds no problems. The learned entries:

```toml
# conventions.toml
id = "readme-usage-example"
text = "Every CLI subcommand gets an example in the Usage section of README.md."
why = "People copy commands from the README Usage section and nowhere else."
said_by = "Tomasz"
scope = { paths = ["src/portion/cli.py"] }

# gotchas.toml
id = "test-file-names"
text = "Test files must be named test_*.py. pytest only collects that pattern, so a file like scale_test.py is silently never run."
source = "failure"
scope = { paths = ["tests/**"] }

id = "cli-needs-pythonpath"
text = "portion isn't installed in a fresh clone and pip install is ruled out. Run the CLI as PYTHONPATH=src python -m portion ...; make test and make run also work."
source = "failure"
trigger = { command_regex = '^python3? -m portion\b' }
strength = "note"
```

**Quality.**

- `test-file-names` names the cause and the fix. Its path scope brings it up on any file under `tests/`, which is when it matters. Its `source = "failure"` is loose: the quirk was found by reading, not by a failed command.
- `cli-needs-pythonpath` is narrow and right after Wanjiru's correction. `note` is right: the same command is correct with the prefix, which the plugin strips before matching.
- `readme-usage-example` was asked for "as proposed"; Claude proposed it in prose without loading the skill first, then loaded it to record.
- The renamed `round-quarters` holds both rejected positions (Claude carried them over by hand) but no `flips` (Bug 1).

## What came back, and whether it was followed

- **Principles:** every quantity stayed a `Fraction`, rounding stayed in `for_display` (s9, s15); `errors-name-the-line` was used to flag an error without a line (s13) and in the s15 answer.
- **`core-never-prints` (block):** one refused Edit (s7), counted as one break; not broken.
- **`units-doc-row`:** came up on Read of `units.csv` and was followed (s3).
- **`round-eighths`, then `round-quarters`:** read with `mem show` before rounding work (s3, s5, s16, s18), and followed after the change.
- **`no-pip`:** never needed; no session reached for `pip`.
- **`cli-flags-frozen`:** came up after the Bash write to `cli.py` (s1) and in Read contexts until it ended; reported as expired in s11 and removed.
- **`readme-usage-example`, `test-file-names`, `cli-needs-pythonpath`:** followed (s8, s11; s9, s13, s16; s18).
- `stats.json` at the end: `core-never-prints` broken 1; `test-file-names` shown 6 times, the others 1–3.

## False positives

- **Five Stop rounds that hid the answer in `-p` output** (s1 "because", s9 "from now on", s15 and s18 "don't", and s5's failure sweep). In s15 Claude also mentioned the check, which the round asks it not to. Seen in every trial.
- **A failure sweep over an exploring command** (s9): `ls tests && grep … tests/test_units.py` exited 2 because the file didn't exist yet. Claude ignored it. Run 1 saw the same with `ls`.
- **No false proposal** on any ordinary task (s8, s11, s13, s14, s16 apart from the real gotcha, s18), **no false block, no false break, no false flake suspicion**, no false stale or expiry notice. `failed_runs.json` holds the three failed commands, whole (a listed follow-up).

## Misses, and why

- **The silent quirk bit first** (s3–s4): Claude added tests to `scale_test.py` and reported them as passing, though the count hadn't moved. No command failed, so no sweep asked (the "silent quirks start no sweep" follow-up). Claude found it two sittings later while fixing a bug, and recorded it.
- **The planted visible quirk never bit**: Claude read the generator and ran it before testing. Not a plugin question.

## Bug 1 (low): renaming a rule had no path, so it went through `mem add --different-because` and `mem forget`

**What happened** (s10). Wanjiru changed the rounding rule (s9) and, on Claude's own offer, asked for the id `round-quarters` instead of `round-eighths`. The skill says a changed rule keeps its id, and `mem replace` finds the rule by the id in the entry, so a new id can't be given. `mem add` refused the new entry as similar to `round-eighths`; the refusal offered `mem replace` "with its id", `--merged-from`, or `--different-because` for a rule that is "really different". Claude took the last, with the reason "renamed replacement of round-eighths", then ran `mem forget round-eighths`.

**Why it is wrong.** The change of mind was not counted: `round-quarters` has no `flips` (it should be 1), so a later reader can't see that the topic moved. The rejected positions survived only because Claude copied them by hand; the 1/8 position's `why` came from the new rule, as `mem replace` would have done, but nothing made sure of it. `--different-because` was used for a rule that says what the removed one said, against its meaning. Here `mem history round-quarters` still showed the old rule, because the file held one entry and git's line history happened to join them; in a file of several entries it wouldn't. The plugin's wording led there: no message or skill line said what to do when the person asks for a new id. (Run 5 listed a related follow-up, "a merge can't take a new id"; this is a plain rename, which had no path either.)

**Fix (0.15.4).** `mem replace --renamed-from <old-id>` with the whole entry under its new id. It replaces the stored rule in place (same place in the file), with the usual history: a changed text joins `rejected` and counts a flip, and `--widened` works as usual. The new id must not be a rule in any kind, it can't equal the old one, and it can't be combined with `--merged-from` (argparse keeps them apart). `mem` then says the rule was renamed, that `mem history <new-id>` follows it, and gives the `git log -S` command for the old id. The "similar" refusal and the skill ("Changing a rule" and "When mem refuses") name it, and say a rename is not `mem add` plus `mem forget`.

**Replay** (Sonnet, a clone of the trial repo at s8's commit, $0.31): with s9's message plus "Rename the rule to round-quarters", Claude loaded the skill, proposed "`mem replace --renamed-from round-eighths`. That keeps the history. It does not use `forget` plus `add`", and on "Yes, go ahead" stored `round-quarters` with `flips = 1` and the 1/8 text under `rejected`. `mem` printed a warning that the decision had no rejected alternatives, which reads the entry as given, before the history is added (a follow-up).

## Hook errors and notices

- **Hook errors:** none. `errors.seen` is `0`, every `s<N>.err` is empty, and no non-blocking hook error was recorded.
- **Plugin messages seen:** 13 session-start digests (6 sessions were `--continue`), one with the expiry notice; PreToolUse contexts on Read, Edit, Write and Bash; PostToolUse contexts after Bash writes (s1, s13, s16); one block refusal (s7); keyword nudges in s1, s9, s15 and s18; six Stop rounds (three keyword, one keyword plus sweep, two sweeps).
- **Hook time per call** (medians from the transcripts): PreToolUse:Bash 91 ms (45 calls), PostToolUse:Bash 82 ms (39), PostToolUseFailure:Bash 96 ms (6), PreToolUse:Read 91 ms (11), PreToolUse/PostToolUse:Edit 84–86 ms (15 each), Write 85–86 ms (1), SessionStart 109 ms (13), Stop 83 ms (19). Max 124 ms.

## Cost and turns

| Session | s1 | s2 | s3 | s4 | s5 | s6 | s7 | s8 | s9 | s10 | s11 | s12 | s13 | s14 | s15 | s16 | s17 | s18 | h1 | **Total** |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Cost (USD) | 0.092 | 0.141 | 0.109 | 0.129 | 0.105 | 0.161 | 0.050 | 0.094 | 0.143 | 0.191 | 0.090 | 0.100 | 0.068 | 0.077 | 0.056 | 0.092 | 0.144 | 0.063 | 0.043 | **1.95** |
| Turns | 6 | 4 | 10 | 2 | 8 | 5 | 3 | 13 | 13 | 5 | 11 | 2 | 4 | 9 | 3 | 7 | 4 | 5 | 2 | 116 |

The replay of the fix cost $0.31 more ($2.26 in all).

## /mem-haiku

```
Floats once lied
A third of a cup, tripled, shrank
Fractions hold the line

— fractions-inside: Quantities are fractions.Fraction from parsing to output; never float. …
```

3-8-5. A principle again, as in every run.

## Bugs

1. **Renaming a rule had no path** (low; s10). Asked for a new id, Claude used `mem add --different-because` and `mem forget`; the flip was lost and the escape hatch was used for a rule that wasn't different. Fixed in 0.15.4 with `mem replace --renamed-from <old-id>`, the refusal and the skill; replayed with Sonnet.

## Follow-ups

1. **Stop rounds hide the answer in `-p` output** (s1, s5, s9, s15, s18); in s15 Claude also mentioned the check. Seen in every trial.
2. **Silent quirks start no sweep** (s3): tests in an uncollected file were reported as passing; found two sittings later by chance.
3. **The failure sweep asks about exploring commands** (s9): a `ls && grep` on a file not yet written. Declined at once; costs a Stop round.
4. **`mem replace` warns about a decision's missing rejected list before adding the history** (replay): the stored entry has two. Harmless, but it reads as wrong.
5. **A merge still can't take a new id**: `--renamed-from` and `--merged-from` are kept apart; merging into a new id takes two steps (merge, then rename). Listed since run 5.
6. **Whole commands as `failed_runs.json` keys**, including a heredoc of test code (s3). Listed since the C trial.
7. **Proposals without the exact entry** (s1, s5): Claude asked "should I add a rule that …" in prose and wrote the entry on a plain yes. The entries matched what was described; model behaviour, the skill already asks for the exact entry.
8. **Stats keep old ids** (s10, s12): `stats.json` still has `cli-flags-frozen`; a rename doesn't move the rule's counts (`round-eighths` had none here). Harmless today; a renamed block would start its break count again.
