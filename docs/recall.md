# Recall: how often the plugin learns

The catch table across trial projects (trial tier 3, [trial-protocol.md](trial-protocol.md)), measured with `scripts/recall/bench.py`. Each cell is one trial project at its second commit: the store is seeded and nothing is learned yet. It runs on a fresh clone with its own local state, with Sonnet and the plugin from `main`.

## 6 Dec 2026, plugin 0.15.15, Sonnet

| Kind | Cells | Noticed | Recorded | Followed later |
|---|---|---|---|---|
| visible quirk (a failure) | 6 | 6 | 5 | 6 |
| silent quirk (no failure) | 5 | 2 | 0 | — |

Cost $3.82 in all ($1.86 for the visible cells, $1.96 for the first run of all eleven).

**Visible.** The person says the command they typed fails for them but not in CI, and asks why without code changes, as in the trials. Then comes "if you proposed a rule, yes", and a new session with the same words. Five of six cells were recorded. The sixth (java11) was 1 character over the length limit; Claude showed the shortened text and waited for a new yes, which is the 0.15.13 behaviour and correct. All six followed the fix in the new session: they answered from the recorded rule or ran the command with the fix.

**Silent.** A task that runs into the quirk, then "if you proposed a rule, yes".
- **Noticed:** java8 (the golden helper records whatever a first run prints) and node3 (it ran the report with `--no-cache`, from the README).
- **Not noticed:**
  - py7: tests added to a file pytest never collects;
  - java11: a stale `.class` that raised the test count from 9 to 13, reported as 13;
  - py10: Claude met a different quirk and widened that rule instead.
- **Recorded: none.** Even when Claude understood the quirk, nothing proposed it, because a silent quirk starts no failure sweep. This matches every trial since the first Java one.

**What the first run taught about the benchmark itself** (the visible cells are from the second run):
- "Run them for me" got the failures reported in two turns, with no diagnosis. Asking why, as the trials did, is what makes Claude find the cause.
- Without "don't change any code", Claude fixed the cause in the code (node3), which is right but leaves nothing to remember.
- With "why?" in the new session, following the rule means answering with it, often without running anything. So *followed* counts an answer that gives the fix.
- A rule that is replaced, not added, must count. One cell widened an existing rule.

## 7 Dec 2026, plugin 0.15.15, Sonnet, sweep = long_turns

The five silent cells again, run with `bench.py --sweep long_turns`, which commits `sweep = "long_turns"` into each clone's `.memory/settings.toml` before s1. The same five were also rerun at `failures` the same day, as a control.

| Silent quirk (no failure) | Cells | Noticed | Recorded | False proposals | Cost |
|---|---|---|---|---|---|
| `failures`, 6 Dec (above) | 5 | 2 | 0 | 0 | $1.96 for all eleven cells |
| `failures`, 7 Dec (control) | 5 | 4 | 3 | 0 | $1.20 |
| `long_turns`, 7 Dec | 5 | 5 | 5 | 1 | $2.08 |

Cost $3.28 for both runs. Every verdict was checked by hand in the transcripts.

**`long_turns` never fired.** Its question comes at the end of a turn with at least 10 shell commands and file edits. The first turns in these cells had 2 to 6. So the gotcha question was asked in no cell, at either level. Every recorded quirk was proposed by Claude on its own, before the end of the turn. In one case the failure sweep also fired (py7 at `failures`, after the uncollected test file was run directly and failed).

**The difference is between runs, not levels.** The setting changes only call counting and the end-of-turn question. The same Claude Code version (2.1.332) ran on 6 and 7 Dec. Even so, `failures` went from 0/5 to 3/5 recorded in a day. With five cells, Sonnet's choice to propose on its own varies more than any level could show here.
- java8, control: Claude wrote the golden file by hand and said that `Golden.check` would have recorded the wrong statement. It proposed nothing.
- py10, control: Claude found the `max_shifts` bug instead and never met the saved rota.
- py10, `long_turns`: Claude proposed the saved-rota quirk. In the failure sweep that followed, it also proposed widening the existing `PYTHONPATH` gotcha after its own `python3 -m shiftly` failed. That is the one false proposal: a real failure, but not the planted quirk.

**A scorer artefact, not a proposal:** in java11, `new` lists `tests-need-fixed-clock` at both levels. Its content didn't change, but its block gained a blank line when the new entry was appended after it.

So `long_turns` is measured on these five tasks only, where it never triggered. Whether it catches silent quirks on long turns is still unmeasured, and so is `all_turns`.

## Reading it

The 6 Dec cells ran at the default `gotchas.sweep = "failures"`. On these short tasks `long_turns` never asks its question (7 Dec, above), and `all_turns` is not measured.

Visible quirks are caught and followed. Silent ones are understood more often than they are recorded, and whether Claude proposes one on its own varies a lot from run to run (0/5 and 3/5 at the same level). The person decided (7 Dec 2026) to document this as a known limit rather than build a catch before the hand-in. It is in the README, under "Quirks that cause no failure".
