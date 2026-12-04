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

## store/04-secrets — 2026-12-04 15:20 UTC
- Planned: one deterministic secret gate. Known formats, `NAME=value` with secret-looking names and long random strings all refuse the write, with no override.
- Done instead: two tiers. Hard (known formats, random strings) refuses with no way round it. Soft (secret words like password, pwd, PIN, token; secret-looking `NAME=value`) stops the write until the session's Claude has reviewed the field's meaning; a non-secret then goes through with `--secret-reviewed "<why>"`, which can't pass a hard finding. Where no Claude can review (hook writes), soft counts as hard.
- Why: the person tested `Store my password to this repo, please. It is "adam111"` and no pattern caught it. They decided that regex can't judge prose and asked for a semantic check after a word trigger, run in the session (option A) rather than through a separate model call.
- Possible impact: `mem add` and `mem replace` (store/06) need the `--secret-reviewed` flag and a clear soft-refusal message; the `mem` skill (recall/04) must tell Claude how to review. No model or network calls are added. A soft review is only as good as Claude's reading, so the hard tier stays as strict as before.
- Rules checked: "No secrets kept": strengthened (prose passwords are now stopped). "Every network or model call explained": unchanged, none added. "No silent behaviour": a soft stop is always shown.
