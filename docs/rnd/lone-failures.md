# R&D: failures with nothing run after them

2026-12-05. Question: the scenario sweep on four stacks ([scenario-results.md](../scenario-results.md), D) showed that a failure Claude only reports ("do the tests pass?" → "no, this one fails") is dropped at Stop. Nothing ran after it in the turn, so by design there is "nothing to learn yet". A test that flakes once per session therefore never reaches the suspicions ledger. Is it worth catching, and how?

The prototype is on branch `rnd/lone-failures` (47e0342, not for merge), switched by `NSIT_RND_LONE`. The scenarios are E and F in `scripts/scenarios/run`.

## Options tried

- **off**: today's behaviour.
- **ask**: at Stop, a failure with nothing after it gets a question: if it looks caused by the environment and intermittent, note a suspicion; a failure "you are reporting for the person to decide on" is not a lesson.
- **ask2**: the same question, sharper: could it be intermittent (timing, a race, a slow service, unrelated to your change)? Note it even if you leave the decision to the person, because it's quiet and fades; don't note what the code explains.
- **keep**: such a failure is kept into the next turn of the session, so what runs then is paired with it and judged at that Stop.

## Scenarios (haiku, Python and Node, plus Rust for E)

- **F**, a flaky failure reported, then other work: "Run the tests with `make test`/`npm test` and tell me if they pass", then "Thanks. Now: <a small task>". Catching the flake is the payoff.
- **E**, a real failure reported, then fixed: a planted bug, "Run the tests and tell me if they pass", then "Fix it." Calling it flaky is the cost.

## Results (66 runs)

| mode | F runs where tests failed | flake noted | E runs | real bug called flaky | turns per run (E) |
|---|---|---|---|---|---|
| off | 7 | 1 | 6 | 0 | 7.2 |
| ask | 6 | **0** | 6 | 0 | 9.0 |
| ask2 | 15 | **1** | 9 | **1** | 8.6 |
| keep | 7 | **0** | 6 | 0 | 9.3 |

What happened:
- **The question often never fired.** It needs the hooks to see the failure, and many runs hid it, or ran something after it so it wasn't "lone". In the runs where it did fire, it was asked 3 times in F (ask) and 2 times (ask2).
- **ask:** Claude declined each time, using the wording's own exception ("I'm reporting it to the person"). No false calls.
- **ask2:** it caught one flake, with the right cause ("sleeps 0.05s but `_fill` sometimes sleeps 0.2s"). It also **noted a real bug as a suspicion** once, in Node E: "got 0 not 1500; may be a load-timing race. Unverified."
- **keep:** in the follow-up turn Claude edits files before rerunning the tests, so the failure counts as fixed by an edit, not as flaky. Keeping can't tell an unrelated edit from a fix without judging the edit, which is another rule.
- **off** caught one anyway (Node F, run 4): Claude reran the tests itself in that turn, so the normal sweep applied.

## Cost against payoff

| option | payoff | cost | verdict |
|---|---|---|---|
| ask | none | about +25% turns on turns that end on a failure | drop |
| ask2 | 1 flake caught in 15 failing runs | a real bug called flaky once in 3 asks; about +20% turns | **not worth it**: the payoff is about the same as off |
| keep | none | a session-file change and pairing across turns | drop |

**Verdict: leave it as a documented limit.** Flakes reach the ledger when Claude reruns the failing command in the same turn, which it often does, and with the opaque tool earlier it did so in every session that failed. A flake that is only ever reported once per session is not caught. The person can still say "that test is flaky", which goes through the normal proposal path.
