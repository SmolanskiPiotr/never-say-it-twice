# R&D: failures with nothing run after them

**Their words:**

> Yes, run R&D

**What I did:**
- I prototyped three ways to catch flakes that Claude only reports, on a throwaway branch `rnd/lone-failures` (47e0342), switched by an env variable:
  - ask at Stop;
  - a sharper ask;
  - keep the failure into the next turn.
- I added two scenarios to the runner: E (a real bug reported, then fixed) and F (a flaky failure reported, then other work).
- I ran 66 headless sessions on Python, Node and Rust:
  - ask: caught nothing (Claude used the wording's own exception);
  - the sharper ask: caught 1 flake in 15 failing runs, but called a real bug flaky once;
  - keep: caught nothing (the follow-up edits count as a fix).
- I wrote it up in `docs/rnd/lone-failures.md` with a cost-vs-payoff table: not worth it, left as a documented limit. I added the README line, a note in the scenario results, and a drift-log entry.

**Files changed:** docs/rnd/lone-failures.md (new), docs/scenario-results.md, README.md, docs/drift-log.md, scripts/scenarios/run, scripts/scenarios/README.md; on the R&D branch, the prototype in hooks/stop.py and core/failures.py.

**Where it stands:** the R&D is done. wrapup/03 is committed, not merged. Next is wrapup/04, the review pass, unless they want something else.
