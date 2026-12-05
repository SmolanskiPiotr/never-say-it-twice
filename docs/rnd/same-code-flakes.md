# R&D: flakes by fact, the same code giving different results

2026-12-05. The question: every earlier approach asked Claude, in the moment, to judge whether one failure might be intermittent ([lone-failures.md](lone-failures.md)). That was the weak link: one failure is ambiguous, and Claude rightly won't call it flaky without evidence. Is there a fact that settles it instead?

**The fact:** a command that failed and later passed **on the same code** is nondeterministic by definition. "The same code" is a fingerprint: HEAD, the uncommitted diff, and untracked files that aren't ignored, so it works the same in any language. A pass on a different fingerprint means the code changed: a fix, not a flake.

The prototype is on branch `rnd/same-code-flakes` (ced34bf, not for merge), switched by `NSIT_RND_SAME=1`:
- When a command fails, its bare form (wrappers like `; echo $?` stripped) and the fingerprint are stored locally.
- When it later passes with the same fingerprint, that's a sighting for the suspicions ledger, added without asking Claude, under an id made from the command.
- A pipeline's pass proves nothing and is ignored.
- The scoring, fading and asking-once logic are the existing ones.

## Offline first

On the transcripts of earlier runs: of the 29 flaky runs where the hooks saw a failure, 18 (62%) showed the signature. The current approach caught about 1 in 15.

## Live: 27 runs (Python, Node, Rust; haiku twice, Sonnet once)

| scenario | runs | entered the ledger | raised (the person asked) | wanted |
|---|---|---|---|---|
| D: flaky, sessions without edits | 6 | **4** (one at 9 of 10) | 0 | enter, raise after a few sightings |
| F: flaky failure, then edits | 6 | 0 | 0 | (the edits make it a fix; known) |
| E: a real bug, then fixed | 9 | **0** | 0 | never enter |
| G: a one-off blip | 6 | 4, scores 3–5, fading | 1 (see below) | quiet, fade |

- **D:** before this, flakes reached the ledger in 0 of 12 D and F runs on any model. Now 4 of 6 D runs did, with no judgement involved.
- **E:** a real bug is failure, edit, pass: the fingerprint changes, and it never entered. No false entries in 9 runs.
- **G:** the blip entered once and faded as expected, except one Node run where the question was raised. That run's `npm test` also hit the fixture's real rates race in a later session. Two sightings of `npm test` giving different results on the same code was true, and Claude asked once: "Should I look into the intermittent `npm test` failure now? It failed once and then passed on the same code, and it has happened twice." It also shows the cost of grouping by command: two causes under one entry.
- **Cost:** the fingerprint takes 5–7 ms and runs only for commands that have failed before. One extra small file in local state. No change in turns or tokens; it asks Claude nothing until the threshold.

## Cost against payoff

| | |
|---|---|
| payoff | flakes reach the ledger in most runs where the same command fails and passes without edits, which wasn't the case before on any model; no false entries from real bugs |
| cost | about 80 lines (a fingerprint, a small table, two hook calls); 5–7 ms on commands that failed before; grouping by command can merge causes, and Claude separates them at the question |
| limits | a flake whose failure and pass have edits in between (F) still looks like a fix; a pipe with no printed code is still invisible |

**Verdict: worth building.** It replaces judgement with a fact at the one step where judgement failed. Claude's own `mem suspect` path stays for intermittent problems no command shows.
