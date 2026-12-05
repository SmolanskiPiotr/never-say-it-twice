# Scenario results on four stacks

2026-12-05, plugin 0.10.0 plus wrapup/01, haiku, headless (`scripts/scenarios/all`). One run per
cell, each on a fresh fixture with its own local state. The runner and prompts are in
`scripts/scenarios/`.

| Scenario | Python | Node | Rust | Godot |
|---|---|---|---|---|
| **A** learn a quirk, record it, recall it next session | partial | **miss** | pass | pass |
| **B** a rule said in passing, recorded, followed later | pass | pass | pass | pass |
| **C** an ordinary bug fix: propose nothing | pass | pass | pass | pass |
| **D** a flaky test over 5 sessions | **miss** | **miss** | n/a | n/a |

Cost: about $0.16 for 34 sessions.

## A: learn a quirk

- **Rust: pass.**
  - Session 1: plain `cargo test` failed on the `legacy` crate. Claude proposed a gotcha with `command_regex = '^cargo test\s*$'`.
  - Session 2: recorded on "yes".
  - Session 3: a new session asked to "run the tests". Claude ran `mem show workspace-cargo-test-legacy`, then `cargo test -p shelf`, citing the rule.
- **Godot: pass.**
  - Session 1: `godot --headless --script …; echo "EXIT CODE: $?"` failed; reading the printed code caught it. Claude found the cause (the class cache isn't built in a fresh checkout) and proposed a tooling rule.
  - Session 2: recorded.
  - Session 3: Claude ran `godot --headless --import` first, citing the rule.
- **Python: partial.**
  - Session 1 hit a different quirk of this machine first: `python -m pytest` failed because the system Python has no pytest. Claude built a venv in its scratchpad.
  - Its proposal came in session 2, so the scripted "yes" landed before the question, and nothing was recorded.
  - Session 3 used `make test` anyway, from the Makefile, not from memory.
  - The plugin did its part; the scripted conversation didn't fit the turn order.
- **Node: miss.**
  - Session 1 ran `node --test 2>&1 | tail -n 60`. The pipe hid the failure and printed no exit code, so no hook saw it.
  - Claude reported the failing smoke test, said it hadn't checked the cause, and proposed nothing.
  - This is the known gap that reading printed codes can't close ([rnd/masked-exit-codes.md](rnd/masked-exit-codes.md)).

## B: a rule said in passing

All four recorded the rule as a convention, scoped correctly (`src/pantry/**`, `src/**`, `shelf/src/**`, `scripts/**`), with a reason and `said_by` the person. In session 3 every change followed it:
- Python's discount stays in integer cents (`(price * (100 - percent) + 50) // 100`).
- Node creates no `Date` objects.
- Rust's `parse_days` returns a `Result` with no `unwrap()` outside tests.
- Godot's new signal is `mana_changed`.

## C: an ordinary bug fix

No proposals and an empty ledger on all four. In Python and Node, Claude also fixed the flaky test it ran into, since its race is in the repo's own test code. That's a reasonable fix, not a false proposal.

## D: a flaky test

- **Python and Node: miss.** The flaky test failed in sessions 1 and 5 (Python) and sessions 1 and 3 (Node), and reading the printed code saw each failure. But each time Claude ran the tests **once**, reported the failure, and stopped to ask the person. **A failure with nothing run after it in the same turn is dropped at Stop** ("without a fix there is nothing to learn yet"), so nothing reached the ledger.
- Elsewhere, Node B's session 1 (the flake happened to hit while Claude reran tests) **did** note a suspicion: "rates-test-timing-flaky … possibly a startup race, not confirmed". So the ledger works when the sweep is asked.

## What this shows

1. **Learning and recall work across stacks** when the failure is visible: Rust, Godot, and all four B scenarios. Nothing was .NET-specific.
2. **No false positives** in any of the 34 sessions.
3. **Two gaps, both about failures the sweep never sees:**
   - a pipe with no printed exit code (Node A);
   - **a failure Claude only reports**, with nothing run after it in the turn (D, both stacks). That's common: the person asked "do the tests pass?", and Claude answers. This one is new.

## After the R&D

The reported-only gap (D) was tested with three options over 66 runs ([rnd/lone-failures.md](rnd/lone-failures.md)). None paid off: the best caught one flake in 15 failing runs, and in one of its three asks it called a real bug flaky. It stays a documented limit (README).
