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

## Reading it

Every cell ran at the default `gotchas.sweep = "failures"`. The higher levels (`long_turns`, `all_turns`) also ask on turns without a failure, and are not measured here.

Visible quirks are caught and followed. Silent ones are sometimes understood and never recorded. The person decided (7 Dec 2026) to document this as a known limit rather than build a catch before the hand-in. It is in the README, under "Quirks that cause no failure".
