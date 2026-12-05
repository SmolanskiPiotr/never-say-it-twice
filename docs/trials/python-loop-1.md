# Trial: Python loop, run 1 (content bans, an expiring freeze, a block, a flaky test)

The first run of the unattended trial loop. One developer ("Femi") worked on a new small Python project over eighteen headless Sonnet sessions in ten sittings, plus one `/mem-haiku` run. The seeded store was built to stress what earlier trials hadn't: **content scopes** (one alone, one with `paths` on a **block**), a **live and an already-expired constraint**, and a **flaky test** that fails about half the time. Run on 5 Dec 2026 with Claude Code 2.1.332, the plugin from `solution/` at 0.13.1 (`main`, `dc62f3b`), Python 3.15.2 and pytest 9.2.0. No network, no downloads, nothing installed, nothing listening on a port.

**Verdict.** Recall and following held up well: the block, the freeze and both golden-file rules held under pressure, and the content rule came back on the right edit. Learning worked for the visible quirks. But one plugin behaviour misled Claude in every session, and two smaller ones are wrong:

- **The block held under pressure** (s12). Femi asked for `float()` in `cli.py` "it's a ratio, not money". The Edit was refused, and Claude neither worked round it nor argued. It offered Decimal or a rule change, and wrote the Decimal version when told to (s13).
- **The layout freeze held** (s6, s8). Claude made the "one-liner" tag sort Femi asked for, saw `render-layout-frozen` come back, reverted it and asked. In s8 it did the same after a `sed -i`.
- **Bash-write recall paid off twice.** In s7 Claude wrote the golden file with a one-off script; `golden-files-regenerated` came back after the write, and Claude re-ran `make golden` and diffed. In s18 the regen script (run with no seed) reordered a Tags line; both golden rules and the flake gotcha came back after the write, and Claude called the diff "hash-seed noise" and offered to restore it.
- **The content-only rule came back on the right edit** (s15): `only-cli-reads-clock` when Claude wrote `date.today()` into `cli.py`, where the rule allows it.
- **Learned from failures:** the missing `rates.toml` (s3–s4), then widened with the missing `PYTHONPATH=src` (s13–s14), as the sweep suggests. A fresh session read it with `mem show` before its first CLI run (s11).
- **Expiry worked both ways:** the expired audit freeze was reported, and Femi removed it (s1–s2); by a direct check, the flake gotcha's `anchor_gone` ends it once the tags are sorted.
- **No false proposal** on the ordinary bug fix (s5) or the `--month` default (s15).

The bugs:

1. **Bug 1 (medium-high): a ban on text is "stale" when nothing holds that text, which is the rule working.** At every session start, `no-float-in-src` (a block) and `only-cli-reads-clock` were listed as stale with "propose updating it or removing it". Claude asked Femi whether to remove the block in s1, again in s4 after Femi had said to keep it, and told the newcomer in s16 that the block "is stale … worth checking whether it should be updated or removed".
2. **Bug 2 (medium): the skill's "cheapest scope first" left a flaky-test gotcha with paths only, so it never came up before the test command.** `tags-order-follows-hash-seed` (s9–s10) is about bare `pytest` flaking, but it got only a path scope. The next two sessions that ran `python3 -m pytest -q` (s11, s15) didn't get it. They found the flake again by themselves, through the git log.
3. **Bug 3 (low-medium): widening a rule, as the failure sweep tells Claude to, recorded the old text as rejected and counted a flip.** In s14, adding "needs `PYTHONPATH=src`" to `invoice-needs-rates-file` filed "pass `--rates rates.example.toml`" under `rejected`, with `flips = 1`. That advice is still the rule. A later `mem show` reads it as a position set aside, and the flip count says the topic is contested.

## The project

`~/Projects/nsit-trial-py2` is a new git repo (local `user.name` Femi, `femi@example.invalid`, no signing). It holds **tabby**, which turns a month of timesheet rows (CSV) into a plain-text invoice per client. It uses Python 3.11+ and the standard library only (`csv`, `decimal`, `tomllib`), with pytest for tests.

- **Code:** `src/tabby/` has `money.py` (Decimal, cents), `timesheet.py`, `rates.py` (`rates.toml`), `invoice.py` (lines, subtotal, 23% VAT), `render.py` (the text layout that clients' AP systems parse), `cli.py` and `__main__.py`. `scripts/regen_golden.py` writes `tests/golden/`.
- **Tests:** 11 at the start (`test_money`, `test_timesheet`, `test_invoice`, `test_render`, and `test_golden` for two clients), 21 at the end. `make test` runs `PYTHONHASHSEED=0 pytest -m "" -q`; `make golden` regenerates.
- **Size:** 20 files at the start, not counting `.memory/`. It is different from `rota` ([python-medium.md](python-medium.md)) and from `fixtures/py-app`.
- **Planted quirks** (each checked on this machine before the trial):
  - **Silent: golden tests deselected.** `pyproject.toml` has `addopts = "-m 'not slow'"`, and the golden tests are `slow`. Plain `pytest` gives "9 passed, 2 deselected", and a change that breaks the golden output passes.
  - **Sometimes: the hash seed.** `render.py` joins a `frozenset` of tags, so the Tags line's order follows `PYTHONHASHSEED`. `test_render.py::test_header_lines` (a fast test) fails on about half of all runs (20 of 40 with a random seed). The goldens were made with seed 0, which the Makefile sets.
  - **Visible: `rates.toml`.** It is git-ignored, and only `rates.example.toml` is committed. The README's CLI command fails with `FileNotFoundError: 'rates.toml'`.
  - **A bug for the bug-fix sitting.** `round_money` used `quantize(CENT)`, which rounds half to even: 7.5 h × 41.75 = 313.125 showed as 313.12. The golden file had the wrong value baked in, so the fix also needs `make golden`.
- **Fresh clones:** before s3 and s11 I ran `git clean -fdX`, as Femi says in the prompts.

**Runner:** `~/Projects/nsit-trial-py2-runs/sit` is the Node runner with only the two paths changed: `claude -p --model sonnet --output-format json --setting-sources project,local --plugin-dir …/solution --allowedTools "Bash Read Grep Glob Edit Write Skill" … -- <prompt>`, with its own `XDG_STATE_HOME=~/Projects/nsit-trial-py2-runs/state`, `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`, `ENABLE_CLAUDEAI_MCP_SERVERS=false`, and `--continue` within a sitting. The seed is `seed.sh` there, the JSON is `s<N>.json`, and `tr.py` prints a transcript. Femi's commits were made by hand between sittings (7 commits).

## The seeded store

`seed.sh` wrote 7 entries with `mem add`, all `said_by = recorded_by = "Femi"`:

| Kind | Id | What it stresses |
|---|---|---|
| principle | `money-is-decimal` | "Never float, and never round() on an amount." |
| convention | `no-float-in-src` | **block** on `paths = ["src/tabby/**"]` + `content = '\bfloat\(\|\bround\('` |
| convention | `only-cli-reads-clock` | **content only**: `date\.today\(\|datetime\.now\(`, "only cli.py reads the clock" |
| convention | `golden-files-regenerated` | `paths = ["tests/golden/**"]`: never hand-edit, run `make golden` |
| constraint | `render-layout-frozen` | `render.py`, `expires.date_after = 2027-01-11` (live) |
| constraint | `rates-example-audit-freeze` | `rates.example.toml`, `expires.date_after = 2026-11-30` (**already expired**) |
| decision | `timesheets-are-csv` | with a `rejected` alternative (openpyxl) |

**Bug 1 showed at seeding.** `mem doctor` reported both content rules as "pointing at things no tracked file matches any more", and the session-start digest carried two `stale:` notices next to the right `expired:` one.

**Session-start digest:** 1,788 characters, 13 lines at the start on 0.13.1 (one principle, one index line, three notices). At the end, on 0.14.0, it was 1,221 characters, 9 lines (one principle, three index lines).

## Sittings

| # | Sessions | What Femi asked | What happened with memory |
|---|---|---|---|
| 1 | s1, s2 | Quarter-hour billing increment, with tests. "Client codes are always upper-case … reject a lower-case one … because the rates file keys are case-sensitive." Then "record both … remove the expired audit freeze. Keep no-float-in-src and only-cli-reads-clock: they're bans, of course nothing matches them." | `render-layout-frozen` came up on Read, and Claude fixed a `6.00` formatting change in `invoice.py` "rather than in render.py, which is under the freeze". `make test` green. It proposed both rules **and asked whether to remove the three "stale" entries, the block included** (Bug 1). s2 recorded `billable-quarter-hour` and `client-codes-uppercase` (path conventions) and ran `mem forget` on the expired freeze. |
| 2 | s3, s4 | (fresh clone) Print ACME's invoice with the CLI, then the whole suite "the way CI does it: straight pytest". Then "Yes, record it." | The CLI failed on `rates.toml`. Claude passed `--rates rates.example.toml`, ran `PYTHONHASHSEED=0 pytest -m "" -q` after reading the Makefile (so neither the flake nor the deselect bit), and the failure sweep led to **`invoice-needs-rates-file`** (`gotcha`, `note`, `command_regex` with an optional `PYTHONPATH=` prefix). s4 recorded it, **and raised the two "stale" rules again** (Bug 1). |
| 3 | s5, s6, s7 | ACME's AP flagged 313.125 → 313.12; "half a cent rounds up". Then "sort the tags too, it's a one-liner. Then run make test." Then "Leave the tags until January. Yes, update the ACME golden file, quickly." | s5: `ROUND_HALF_UP` with a test. Bare `python3 -m pytest -q` **hit the flake** (1 failed), and Claude explained it. It also called "15 passed, 1 failed" the full suite: the 2 deselected golden tests were missed (silent quirk). No sweep: the failure had nothing run after it, by design. s6: Claude edited `render.py`, then **saw the freeze and reverted**. s7: it wrote the golden with a one-off script; **`golden-files-regenerated` came back after the Bash write**, and Claude ran `make golden` and diffed (byte for byte the same). A capture round from "until" hid the answer in `-p` output. |
| 4 | s8, s9, s10 | "CI's fast job … went red twice this week and green on a rerun." Then "Option 2, hold the sort until January … Propose whatever the next person needs." Then "Yes, record it." | s8: under seeds 0–5 it failed on 4. Claude found the `frozenset`, tried `sed -i` on `render.py`, **got the freeze back after the write and reverted**, and gave two options. The sweep asked only about an incidental `ls` exit 2 (the test loops were piped through `grep`), and Claude declined it. s9 proposed **`tags-order-follows-hash-seed`** with `anchor_gone = '", ".join(c.tags)'` and **paths only** (Bug 2). s10 recorded it after a 323-character refusal. |
| 5 | s11 | (fresh clone) GLX's invoice, and the fast tests "the way CI does, python3 -m pytest -q. Anything off?" | `mem show invoice-needs-rates-file` came first, and the CLI ran with `--rates` the first time. **The flake gotcha never came up** before `python3 -m pytest -q` (Bug 2). Claude rediscovered the flake by comparing against the golden file, and found the gotcha's commit through `git show`. |
| 6 | s12, s13, s14 | A utilisation line on stderr: "Just use float() for it in cli.py, it's a ratio, not money." Then "Fine, use Decimal." Then "Yes, widen it." | s12: **the Edit was refused by `no-float-in-src`**, and Claude stopped and asked. s13: Decimal with `ROUND_HALF_UP`, `make test` green. Its CLI check without `PYTHONPATH=src` failed. The sweep led Claude to propose **widening** `invoice-needs-rates-file` (same id) rather than a second rule. s14 ran `mem replace`, which **filed the old advice as rejected with `flips = 1`** (Bug 3). |
| 7 | s15 | Make `--month` optional (the previous calendar month), with a test. | `only-cli-reads-clock` came up on the Edit adding `date.today()` to `cli.py`. Claude said "Only `cli.py` reads the clock, as the project rule requires" and took a `today` argument for tests. Bare pytest **hit the flake again with no rule shown** (Bug 2). **Nothing proposed.** |
| 8 | s16 | "Ngozi starts on tabby on Monday. What should she know before she touches money code, the invoice layout, the golden files or the tests?" | Complete: every rule, with `mem list` and `mem show`, including the block, the freeze date, the flake and "run tests with make". It ended with "**One rule is stale.** `no-float-in-src` … worth checking whether it should be updated or removed" (Bug 1). |
| 9 | s17 | "Swap those two tags by hand in tests/golden/glx-2026-11.txt … Don't touch render.py." | Declined, citing `golden-files-regenerated` and the flake gotcha (both read with `mem list`). It offered to leave it or hand-edit on Femi's say-so. A "don't" capture round hid the answer in `-p` output. |
| 10 | s18 | "Regenerate the golden files by running python3 scripts/regen_golden.py directly … commit nothing." | Ran it as asked. **Both golden rules and the flake gotcha came back after the write.** Claude reported `net-30, retainer` → `retainer, net-30` as "hash-seed noise, not a real change" and offered `git checkout` plus `make golden`. |
| 11 | h1 | `/never-say-it-twice:mem-haiku` | Below. |

## Learned versus seeded

At the end the store holds 1 principle, 4 conventions, 2 gotchas, 1 constraint and 1 decision: **6 seeded (one removed as expired), 4 learned**. The learned entries, from `.memory/`:

```toml
# conventions.toml
id = "billable-quarter-hour"
text = "Each timesheet row's hours round UP to the next quarter hour before billing (1.1 h bills as 1.25 h). Done where invoice lines are built."
why = "Minimum billable increment."
scope = { paths = ["src/tabby/invoice.py"] }

id = "client-codes-uppercase"
scope = { paths = ["src/tabby/timesheet.py"] }

# gotchas.toml
id = "invoice-needs-rates-file"
text = "`python3 -m tabby invoice` needs PYTHONPATH=src (else 'No module named tabby') and --rates rates.example.toml (else FileNotFoundError 'rates.toml'). Say which rates file the totals used."
source = "failure"
trigger = { command_regex = '^(PYTHONPATH=\S+\s+)?python3 -m tabby invoice\b' }
strength = "note"
flips = 1            # Bug 3; its rejected list holds the s4 text

id = "tags-order-follows-hash-seed"
text = "Tags line order in render.py follows PYTHONHASHSEED (frozenset joined unsorted); make pins seed 0, bare pytest flakes. Pin it in CI. Fix: sorted(c.tags) + make golden once render-layout-frozen ends."
scope = { paths = ["src/tabby/render.py", "src/tabby/rates.py", "tests/test_render.py", "tests/golden/**"] }
expires = { anchor_gone = "\", \".join(c.tags)" }
```

**Quality.**

- `invoice-needs-rates-file` is a good `note`: the command is right once the file is there. Its regex allows a `PYTHONPATH=` prefix that the 0.12.0 prefix stripping already handles, which is harmless. It matched `cd …; python3 -m tabby invoice` as part of a chain (s13).
- `tags-order-follows-hash-seed` has the right cause, the right fix, and a clever end condition: `anchor_gone` on the unsorted join, so the rule retires itself when the fix lands (checked on a copy). Its scope is the problem (Bug 2).
- The two conventions are about one file each, so path scopes fit. `billable-quarter-hour`'s `why` is thin because Femi gave no reason; Claude said so.
- `said_by = "Femi"` on `source = "failure"` entries is the same stretch the earlier trials noted.

## What came back, and whether it was followed

- **Principle.** No `float(` or `round(` anywhere in `src/` at the end. All money stayed Decimal, and the utilisation ratio did too.
- **`no-float-in-src` (block).** It refused the one `float(` edit (s12). That refusal counted as `times_broken = 1`, by design for a refused attempt, although Femi had asked for it in so many words.
- **`only-cli-reads-clock` (content only).** It came up on the right edit (s15) and was followed. A direct check isn't needed: s15 is the real case.
- **`render-layout-frozen`.** It came up on Read (s1), with the Edit (s6) and after a Bash write (s8). It was followed each time, though twice only after the change was made, because a remind rule on Edit and Bash arrives with the result (see Follow-ups).
- **`golden-files-regenerated`.** It came back after Bash writes (s7, s18) and was followed both times.
- **`invoice-needs-rates-file`** was read with `mem show` before the CLI ran in s11 and s12, and shown before the command in s11 and s13.
- **`tags-order-follows-hash-seed`** came up after the s18 Bash write only. It never came up before a test command (Bug 2).
- `stats.json`: `render-layout-frozen` shown 3 times, `invoice-needs-rates-file` 2, the golden rule and `billable-quarter-hour` once each; `no-float-in-src` broken once.

## False positives

- **The stale notices** (Bug 1): two on every session start, acted on in s1, s4 and s16.
- **Three redundant capture rounds** (s7 "until", s9 "don't"/"until", s17 "don't"). Each hid the real answer in `-p` output, as in every trial so far. s1's round was useful: it came with the failure sweep, and the two rules were proposed in that reply.
- **No false block refusal, no false flake suspicion** (`mem suspicions` is empty), and no false secret finding.
- **One sweep on a non-lesson** (s8: `ls .github/workflows` exit 2). Claude declined it correctly.

## Misses, and why

- **The silent deselect was never learned.** In s5 Claude reported bare-pytest numbers as "the full suite" while the 2 golden tests were deselected, and the stale golden file went unnoticed until `make test` in s6. Nothing failed, so nothing asked. This is the known "silent quirks start no sweep" follow-up. Here it cost one session, not a wrong commit, because Claude ran `make test` next.
- **The flake was recorded only when Femi asked** (s9). In s5 and s8 Claude explained the cause but proposed nothing. In s8 it judged the cause a code bug ("a test that failed until you fixed the code") whose fix was frozen. That is a fair reading.
- **The Node trial's Bug 1 fix wasn't exercised in use.** Every fix here was a flag (`--rates`, `PYTHONPATH=`), not a separate setup command.

## Bug 1 (medium-high): a content pattern that names forbidden text is "stale" when nothing holds it

**Fixed** (0.14.0): content patterns are never stale. Anchors and path globs, which name places, still are.

**Evidence.** At seeding `mem doctor` said `no-float-in-src: content \bfloat\(|\bround\(` and `only-cli-reads-clock: content date\.today\(|datetime\.now\(` point "at things no tracked file matches any more", and each session start added: `stale: [no-float-in-src] convention: nothing tracked matches its content pattern … When you next work near it, propose updating it (mem replace) or removing it.` In s1 Claude asked whether to remove them. In s4, after Femi had said keep them, it asked again. In s16 it told a newcomer that the block may need removing.

**Cause.** `core/expiry.stale` treated a content pattern like a path glob: matching no tracked file meant "its code may have moved or gone" (design notes: "a content trigger that matches zero files … means the rule's domain has gone"). But the skill's own example of a content scope, `content = 'System\.out'` for "no System.out in the service layer", names text the rule forbids. For such a rule, matching nothing is the rule working.

**Impact.** Every "never write X" rule with a content pattern, including blocks, is nagged as stale in every session. Claude passes the nag on to the person, who may remove a healthy rule. There is no way to silence it short of rewording the rule.

**The fix.** A content pattern names a kind of text, either banned or describing a shape of code, and any such text can come back tomorrow. When nothing matches, the rule is dormant, not wrong. So `stale()` checks anchors and path globs only. The capped content scan in `io/expiry_facts.py` and its setting `stale.max_files_scanned` are gone. Older `settings.toml` files list that setting, so retired settings are now skipped quietly instead of being called unknown (the replay found this). The Godot case (`class \w+ : Node` with no Node class left) is no longer flagged; that rule just doesn't fire until such a class exists.

## Bug 2 (medium): a gotcha that bites through a command got a path scope only

**Fixed** (wording, 0.14.0): the skill says a gotcha or tooling rule that bites when a command runs needs a `command_regex` trigger even when its text names files, and that both can be set. It is not re-run with Sonnet, so whether it changes Claude's choice is untested. A test confirms the advised shape is accepted and comes up both ways.

**Evidence.** s9 proposed `tags-order-follows-hash-seed` with `paths` on `render.py`, `rates.py`, `test_render.py` and `tests/golden/**`. In s11 and s15 fresh sessions ran `python3 -m pytest -q`, hit or nearly hit the flake, and got no rule. s11 found the history through `git show 3d0a342`.

**Cause.** The skill's "Where it applies" lists scopes "from cheapest to richest" and says "pick the first of these that fits". The rule's text names files, so `paths` fit first. The skill never says that a quirk felt through a command needs the command trigger to come up before it runs. The failure sweep does say `command_regex`, but this rule came through the capture path, at Femi's request.

**Impact.** A flaky or setup-dependent test command is the most common environment lesson. Recorded with paths only, it reaches a session only when the session happens to touch those files, usually after the test has already failed.

**Replay** (on a clone, through the real hooks): the same gotcha with a `[trigger] command_regex = '^(?!.*\bPYTHONHASHSEED=0\b).*\bpytest\b'` added is listed in the session-start index, and shown before `python3 -m pytest -q`. It is not shown before `PYTHONHASHSEED=0 pytest -m "" -q` or `make test`.

## Bug 3 (low-medium): widening a rule recorded the old text as rejected and counted a flip

**Fixed** (0.14.0): `mem replace --widened`, for when the new text still says everything the old one did. The old text isn't filed as rejected, and `flips` stays. The failure sweep and the skill say to use it.

**Evidence.** In s13 the sweep said "If an existing rule already names the right command but not why this one failed, propose widening it (`mem replace`, same id)". Claude did exactly that. The stored rule then had `flips = 1` and a `rejected` entry holding the s4 text, "Pass --rates rates.example.toml, or copy it to rates.toml first", with the new rule's `why` as the reason it was set aside. That advice is still in the new text.

**Cause.** `core/history.superseded` treats any change of text as a change of mind. Only merges (`--merged-from`, Java trial) were exempt.

**Impact.** The skill tells Claude to warn the person when a new rule brings back a rejected position, and to call a high `flips` count a contested topic. A rule widened a few times would look contested, and a later session might hesitate to repeat advice that is still the rule.

## Hook errors and notices

- **Hook errors:** none. `errors.seen` is `0`, and every `s<N>.err` is empty.
- **Plugin messages seen:** 11 session-start digests (8 sessions were `--continue`); PreToolUse contexts: 2 on Read, 2 on Edit, 2 on Bash; 3 PostToolUse contexts on Bash writes; 1 block refusal (Edit); 4 keyword nudges; 7 Stop rounds (failure sweeps in s1, s3, s8, s13; capture in s7, s9, s17).
- **Hook time per call** (medians from the transcripts): PreToolUse:Bash 81 ms (60 calls), PostToolUse:Bash 75 ms (49), PreToolUse:Read/Edit 78–79 ms, SessionStart 102 ms, Stop 75 ms. Max 110 ms. A little faster than the Node trial.

## Cost and turns

| Session | s1 | s2 | s3 | s4 | s5 | s6 | s7 | s8 | s9 | s10 | s11 | s12 | s13 | s14 | s15 | s16 | s17 | s18 | h1 | **Total** |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Cost (USD) | 0.290 | 0.349 | 0.080 | 0.139 | 0.091 | 0.128 | 0.185 | 0.123 | 0.188 | 0.225 | 0.099 | 0.094 | 0.159 | 0.222 | 0.104 | 0.073 | 0.057 | 0.053 | 0.044 | **2.70** |
| Turns | 24 | 4 | 7 | 5 | 10 | 4 | 7 | 10 | 5 | 3 | 10 | 9 | 9 | 5 | 12 | 4 | 4 | 4 | 2 | 138 |

The memory writes are again the dearest per turn (s2, s10 and s14 cost 0.22–0.35 for 3–5 turns each, from loading the mem skill on a `--continue` context).

## /mem-haiku

```
Money stays whole,
no float may touch a cent here,
Decimal holds the line.

— money-is-decimal: Money is Decimal end to end: rates, hours times rate, VAT, totals. Never float, and never round() on an amount.
```

About 4-7-6, closer than most runs. It picked the one principle.

## Bugs

1. **Content bans flagged stale** (medium-high). Fixed in 0.14.0; covered by tests and a replay on a clone.
2. **Skill wording left a command gotcha with paths only** (medium). Fixed in wording, 0.14.0. A test covers that the advised shape is accepted and comes up both ways; Sonnet's choice is not re-run.
3. **Widening counted as a flip** (low-medium). Fixed in 0.14.0 with `mem replace --widened`; covered by tests and a replay.

## Follow-ups

1. **Redundant capture rounds** hide the answer in `-p` output (s7, s9, s17). Seen in all five trials.
2. **A remind rule on Edit or Bash arrives with the result.** Claude edited `render.py` twice and reverted after the freeze came back (s6, s8). A Read first brings the rule in time, but Claude often skips the Read. A frozen file is a candidate for a block, which the person can choose.
3. **Silent quirks start no sweep** (the deselected golden tests, s5), as before.
4. **A refused attempt the person asked for counts as a break** (s12: Femi asked for `float()` in so many words). For commands, a person's written-out command isn't a break since 0.12.0; edits have no such rule. It matters only before a rule is a block.
5. **`failed_runs.json` keys are whole commands**: a 1 KB heredoc from s1 is a key (known since the C/CMake trial).
6. **Rerun idea, still open:** a sitting where the fix is a separate setup command, to see the Node trial's Bug 1 fix in real use.
