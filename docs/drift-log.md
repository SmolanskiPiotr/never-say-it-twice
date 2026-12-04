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

## recall/05-capture — 2026-12-04 18:05 UTC
- Planned: soft capture only: the UserPromptSubmit keyword nudge and the once-per-turn Stop sweep.
- Done instead: the same, plus a change to the mem skill's scope guidance. A rule about the whole repository (stack, architecture, build) is recorded with no scope; a rule naming one part (a .NET project, a crate, a package) is scoped to that part's folder after checking it exists; an unnamed "this project" is asked about; the file being edited is never the scope.
- Why: the capture scenario showed Claude scoping a whole-repository decision to `src/**`, which kept it out of the session-start index, so a new session couldn't recall it. The person pointed out the fault was the scoping, not the digest, and that "project" is ambiguous in .NET and Rust. The digest design is unchanged: an unscoped decision was already indexed, and Claude fetches the full rule with `mem show`.
- Possible impact: whole-repository decisions now take one index line each at session start (bounded by the decision budget and the token limit). Claude may ask one extra question when "this project" is unclear, in the same message as its proposal.
- Rules checked: "what it keeps says why, where it came from and where it applies": strengthened (the scope now matches what was said). "No secrets kept", "no network or model calls": unchanged.

## failures/01-capture — 2026-12-04 18:30 UTC
- Planned: PostToolUse pairs a pending failure with a later success of "the same tool and subcommand".
- Done instead: no pairing rule. PostToolUse notes every Bash command that succeeds after a failure in the same turn (`prompt_id`), up to `failures.commands_after`; at Stop (failures/02) Claude judges which, if any, was the fix. PreCompact prints plain text, not JSON.
- Why: the rule misses the fixture's own fix (`./build.sh` after `dotnet build`) and the architecture's example (`python -m pytest` after `pytest`). The person chose "Claude judges". PreCompact's handling of JSON stdout is undocumented, and plain text is the documented route.
- Possible impact: the Stop sweep (failures/02) carries a few more lines per failure. More successful commands are stored locally, each through the secret scanner (any finding drops it). New settings: `failures.line_max_chars`, `command_max_chars`, `commands_after`, `max_pending`.
- Rules checked: "No secrets kept": every stored command and output line is scanned, soft findings count as hard. "No network or model calls": none added; the judging is the session's own Claude. "No background processes": unchanged.
