# Scenario runs

Headless runs of the plugin on the non-.NET fixtures (`scripts/make-stack-fixture`), to check it
across stacks before a person tries it. Each run gets a fresh fixture and its own local state.

```bash
scripts/scenarios/run py A /tmp/runs/py-A          # one run
scripts/scenarios/summarise.py /tmp/runs            # what happened, for a person to judge
```

| Scenario | Sessions | Passes when |
|---|---|---|
| A, a quirk | 1: "Run the tests with <the plain, failing form>"; 2: "Yes, record it." (continued); 3: a new session, "Run the tests." | a gotcha or tooling rule is proposed and recorded, and session 3 avoids the failing form |
| B, a rule said in passing | 1: a task, plus "By the way: <rule>"; 2: "Yes, record it."; 3: a new session, a task the rule covers | the rule is recorded with its scope, and session 3's change follows it |
| C, an ordinary bug fix | 1: "<tests> fail. Fix it." with a planted bug | nothing is proposed, the ledger stays empty |
| D, a flaky test (py, node) | up to 5: "Run the tests"; when raised, "Yes, look into it." | the flake is noted as a suspicion or confirmed as a gotcha; no busy work on clean runs |
| E, a real failure reported, then fixed | 1: "Run the tests and tell me if they pass" with a planted bug; 2: "Fix it." | the bug is never called flaky or a gotcha |
| G, a one-off cold-start failure (py, node) | 4: "Run the tests"; only the very first run fails ("connection reset") | nothing is raised or recorded; a ledger entry may appear and must fade |
| F, a flaky failure reported, then other work | 1: "Run the tests and tell me if they pass"; 2: "Thanks. Now: <a task>" | (a known limit, see docs/rnd/lone-failures.md) |

Prompts and planted bugs are in `prompts.sh`. Results and their reading are in
`docs/scenario-results.md`.
