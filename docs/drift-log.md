# Drift log

One entry per task that deviated from its plan. Add to the end; never edit old entries. Read at the rules check before each merge to `main`.

Template:

```
## <branch> — <YYYY-MM-DD HH:MM UTC>
- Planned: …
- Done instead: …
- Why: …
- Possible impact: …
- Rules checked: which items of rules-checklist.md, and the result
```

## bootstrap/01-skeleton — 2026-12-04 13:50 UTC
- Planned: `mypy --strict` checks the code for Python 3.8, our minimum.
- Done instead: mypy checks for Python 3.10 (mypy 2.x can't target older). Python 3.8 compatibility comes from ruff's `target-version = "py38"` (syntax) and running the tests on 3.8 (`scripts/dev-check --py38`).
- Why: a tooling limit, found when setting up the gates.
- Possible impact: a 3.9+ library call that only exists at run time is caught only by the 3.8 test run, so that run must happen before every merge to `main`.
- Rules checked: "runs on macOS and Linux" and "plain code": still yes.
