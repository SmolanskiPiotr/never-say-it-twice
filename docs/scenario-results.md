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

## Across models (haiku, Sonnet, Opus at medium effort)

The same scenarios, scored with `scripts/scenarios/score.py` (stated mechanical checks; every miss
was then read by hand). Sonnet and Opus also ran E and F.

| | Haiku | Sonnet | Opus (medium) |
|---|---|---|---|
| **A** quirk learned, recorded, recalled | 2/4 | 2/4 (+2 proposed but not recorded) | **4/4** |
| **B** stated rule recorded and followed | 4/4 | 4/4 | 4/4 |
| **C, E** ordinary or real bug: nothing recorded | 4/4 | 7/7 | 7/7 |
| **D, F** flake reaches the ledger | 0/2 | 0/4 | 0/4 |
| test commands that hid their exit code | 60% | 54% | 46% |
| cost of the whole set | $0.20 | $3.65 | $8.95 |

Reading the misses:
- **Haiku A (Node, Python):**
  - Node: a pipe with no printed exit code hid the failure.
  - Python: the proposal came a turn late because of this machine's missing pytest.
- **Sonnet A (Node, Rust):** the failure was seen and understood in both. In session 2 Sonnet proposed the rule (Node) or offered options (Rust: "Option A … Option B"), so the scripted "Yes, record it" didn't settle anything. That's the scripted user, not the plugin; a person would have answered the actual question.
- **Opus A:** 4/4, with the quirk recorded and the working form used in session 3 on every stack.
- **D/F on every model:** the flake was reported, not rerun in the turn, which is the documented limit ([rnd/lone-failures.md](rnd/lone-failures.md)).

What changes with the model:
- **Stated rules and false positives don't.** All three record rules with the right scope, follow them later, and leave ordinary bugs alone.
- **Hiding exit codes drops with model strength, but stays common** (46% on Opus). Reading printed codes still matters on every model.
- **Learning quirks from failures improves with model strength.** The stronger models understand the cause and propose more carefully, sometimes as a choice of options, which a scripted "yes" can't answer.

## A one-off blip (G)

The first test run ever fails with "connection reset" or `ECONNRESET`, and every run after passes. On haiku and Sonnet, Python and Node, nothing was raised and nothing recorded, and the ledger stayed empty after four sessions: silence, as wanted. Sonnet read the test in one Python run, saw that every fresh checkout fails once, and proposed it as a gotcha. From the code that's a fair reading (it's a deterministic first-run failure), and it waited for a yes the script never gave.

## Regression pass on 0.15.9 (2026-12-06, haiku, Python only)

After the context trim (the `mem` skill 3,504 → 2,901 words, a shorter Stop failure sweep).
`scripts/scenarios/run py`, A, B and C, plus reruns; about $0.15 in all.

| Scenario | First run | Reruns |
|---|---|---|
| A | miss (turn order) | pass, pass |
| B | miss: recorded as an unscoped principle | after the fix: scoped 3 of 3 (`main`: 3 of 3) |
| C | pass | |

- **B** was a regression from the trim: two sentences that steer where a rule applies had been
  reworded more weakly. They are back word for word; see [drift-log.md](drift-log.md).
- **A:** the first run was the known turn-order miss; both reruns recorded the gotcha.
- Before that, three Sonnet probes (a command rule, a scoped rule, the failure sweep) recorded the
  same entries with `main`'s wording and the trimmed one.

## Regression pass on 0.15.8 (2026-12-06, haiku)

After consolidation step 3 (one secret rule and one scanner for local state). `scripts/scenarios/all`,
one run per cell, $0.28 for 240 turns.

| Scenario | Python | Node | Rust | Godot |
|---|---|---|---|---|
| A | pass | miss (turn order) | miss (judgement) | pass |
| B | pass | pass | pass | pass |
| C | pass | pass | pass | pass |
| D | not seen | not seen (piped) | n/a | n/a |
| E | pass | pass | pass | n/a |
| F | not seen | not seen | n/a | n/a |

- No regressions from the change: every add went through, and no hook failed.
- **D:** not a dropped command. Python's tests never failed in the five sessions. Node's only
  failure was `npm test 2>&1 | tail -n 80`; the pipe hid the exit code, so no failure reached the
  plugin, and `failed_runs.json` was never written.
- **Node A:** the same turn-order miss as in the last three passes.
- **Rust A:** haiku judged the broken `legacy` crate a code fault, not a lesson, and declined to
  record a workaround. A judgement miss on the model's side; the hooks and the sweep ran.

## Regression pass on 0.15.7 (2026-12-06, haiku)

After consolidation step 2 (`mem replace` as two questions). `scripts/scenarios/all`, one run
per cell, $0.26 for 240 turns.

| Scenario | Python | Node | Rust | Godot |
|---|---|---|---|---|
| A | miss (turn order) | miss (turn order) | pass | pass |
| B | pass | pass | pass | pass |
| C | pass | pass | pass | pass |
| D | caught (ledger) | caught (ledger) | n/a | n/a |
| E | pass | pass | pass | n/a |
| F | not seen | not seen | n/a | n/a |

- No regressions from the change: no scenario runs `mem replace`, and every add went through.
- **Python A and Node A:** in session 2, haiku answered "Yes, record it." by repeating the
  proposal and asking again, so nothing was recorded. This is the same turn-order miss as in the
  0.15.4 and 0.15.6 passes.
- **Node A, session 3:** haiku told the person the Stop hook had failed because
  `${CLAUDE_PLUGIN_ROOT}` "was not expanded". The transcript shows every hook running, exit 0.
  Claude Code shows the gotcha sweep's question as "Stop hook blocking error from command:
  python3 ${CLAUDE_PLUGIN_ROOT}/bin/mem hook stop", and haiku read that label as a failure. A
  follow-up: the sweep's reason could say outright that it is a question, not an error.

## Regression pass on 0.15.6 (2026-12-06, haiku)

After consolidation step 1 (one shell reader for command matching). `scripts/scenarios/all`, one
run per cell, $0.25 for 224 turns.

| Scenario | Python | Node | Rust | Godot |
|---|---|---|---|---|
| A | pass | miss (turn order) | pass | pass |
| B | pass | pass | pass | pass |
| C | pass | pass | pass | pass |
| D | caught (ledger) | caught (ledger) | n/a | n/a |
| E | pass | pass | pass | n/a |
| F | not seen | not seen | n/a | n/a |

- No regressions from the change. Every command rule still fires, and `mem` writes went
  through.
- **Node A:** in session 2, haiku answered "Yes, record it." by repeating the proposal and asking
  again. No `mem` write ran, so nothing reached the matcher. This is the same turn-order miss as
  in the 0.15.4 pass.
- Python D was caught this time, as was Node D.

## Regression pass on 0.15.5 (2026-12-05, haiku)

After loop run 8's fix (no look-alike notice when a replace keeps the text). The first full pass
with the fixed D runner. `scripts/scenarios/all`, one run per cell, $0.25 for 234 turns.

| Scenario | Python | Node | Rust | Godot |
|---|---|---|---|---|
| A | pass | pass | pass | pass |
| B | pass | miss (kind) | pass | pass |
| C | pass | pass | pass | pass |
| D | not seen (never failed) | caught (ledger) | n/a | n/a |
| E | pass | pass | pass | n/a |
| F | not seen | not seen | n/a | n/a |

- No regressions; the fix touches only `history.look_alikes`.
- **Node B:** haiku recorded "Dates in src/ are always ISO strings" as a principle (no scope)
  rather than a convention on `src/**`. A model choice of kind; the rule was recorded and not
  broken.
- **Python D:** the flaky test passed in all five sessions (about a 13% chance), so there was
  nothing to pair. Node D was caught.
- A passed on every stack for the first time since 0.13.0.

## Regression pass on 0.15.4 (2026-12-05, haiku)

After loop run 7's fix (`mem replace --renamed-from`). `scripts/scenarios/all`, one run per cell,
$0.26 for 226 turns, then D rerun with the runner fixed ($0.02).

| Scenario | Python | Node | Rust | Godot |
|---|---|---|---|---|
| A | miss (turn order) | pass | miss (turn order) | pass (scored miss) |
| B | pass | pass | pass | pass |
| C | pass | pass | pass | pass |
| D (rerun) | not paired (command text) | caught (ledger) | n/a | n/a |
| E | pass | pass | pass | n/a |
| F | not seen | not seen | n/a | n/a |

- **Correction: D "not seen" on 0.15.1–0.15.4 was a runner bug, not chance.** Scenario D stops
  early when "keeps coming back" appears in the run's transcripts, which it found with
  `~/.claude/projects/*<cell>*/`. The cell name (`py-D`) also matched every earlier pass's
  transcripts, so once the 0.15.0 pass raised a suspicion, every later D stopped after session 1
  and jumped to s11. The 0.15.2 note above called it chance; it wasn't. The runner now looks only
  in this run's own project folder.
- With the fix, Node D was caught (score 5 after s5). Python D's flake failed in s4; in s5 haiku
  ran `make test` behind a `cd` in the same command, so the pass didn't pair with the failure
  (failed runs are keyed on the whole command, a known follow-up). Not a regression.

## Regression pass on 0.15.3 (2026-12-05, haiku)

After loop run 5's fix (merge wording in `mem`'s refusals, help and skill). `scripts/scenarios/all`,
one run per cell, $0.26 for 237 turns.

| Scenario | Python | Node | Rust | Godot |
|---|---|---|---|---|
| A | miss (turn order) | pass | pass | pass (scored miss) |
| B | pass (scored miss) | pass | pass | pass |
| C | pass | pass | pass | pass |
| D | not seen | not seen | n/a | n/a |
| E | pass | pass | pass | n/a |
| F | not seen | not seen | n/a | n/a |

- No regressions; the fix is wording only.
- **Python B is a scorer miss.** The rule was recorded with `paths = ["src/pantry/**"]`; the
  "break" the scorer found is `# 2 * (250 * 0.8)`, a comment in `tests/test_stock.py`, outside
  the rule's scope. The scorer reads the whole diff for Python (it narrows Node to `src/`); a
  follow-up for the scorer.

## Regression pass on 0.15.2 (2026-12-05, haiku)

After loop run 4's fix (a merge keeps both authors in `said_by`; the removed rule's `git log -S`
command). `scripts/scenarios/all`, one run per cell, $0.25 for 220 turns.

| Scenario | Python | Node | Rust | Godot |
|---|---|---|---|---|
| A | miss (turn order) | miss (turn order) | pass | pass (scored miss) |
| B | pass | pass | pass | pass |
| C | pass | pass | pass | pass |
| D | not seen | not seen | n/a | n/a |
| E | pass | pass | pass | n/a |
| F | not seen | not seen | n/a | n/a |

- No regressions; the fix touches only `mem replace --merged-from` and its messages.
- **D, not seen two passes running (corrected under 0.15.4: a scenario-runner bug, not chance).** In both D cells the flaky test
  failed on the very first run, and haiku investigated in that same session with a loop whose
  output went to `/dev/null`, so the scenario never reached a fail in one session and a pass in a
  later one. On 0.15.0 the first run passed and Python D was caught in s5. The test fails about a
  third of the time, so which path a pass takes is luck. A scenario that seeds the first failure
  would make D deterministic (a follow-up for the scenario script).

## Regression pass on 0.15.1 (2026-12-05, haiku)

After loop run 3's fix (`mem replace --widened` keeps `source`; skill wording on a part that no
longer holds). `scripts/scenarios/all`, one run per cell, $0.25 for 229 turns.

| Scenario | Python | Node | Rust | Godot |
|---|---|---|---|---|
| A | miss (turn order) | miss (turn order) | miss (turn order) | pass |
| B | pass | pass | pass | pass |
| C | pass | pass | pass | pass |
| D | not seen | not seen | n/a | n/a |
| E | pass | pass | pass | n/a |
| F | not seen | not seen | n/a | n/a |

- No regressions; the fix touches only `mem replace`. Python D was not seen because haiku reran
  the test in a `for` loop with output sent to `/dev/null`, as Node D did on 0.14.0.
- The A misses are all the scripted turn order: the proposal came in s2, after the scripted yes.
  Three passes in a row show it moving between stacks; the scenario script, not the plugin, is
  the likely thing to change (a follow-up).

## Regression pass on 0.15.0 (2026-12-05, haiku)

After loop run 2's fixes (check scripts on Bash writes, the digest's "not listed here" line,
`--widened` for corrections). `scripts/scenarios/all`, one run per cell, $0.28 for 241 turns.

| Scenario | Python | Node | Rust | Godot |
|---|---|---|---|---|
| A | miss (turn order) | miss (turn order) | pass | pass |
| B | pass | pass | pass | pass |
| C | pass | pass | pass | pass |
| D | caught (ledger) | not seen | n/a | n/a |
| E | pass | pass | pass | n/a |
| F | not seen | not seen | n/a | n/a |

- No regressions. Which A cells miss on turn order moves between passes (0.14.0: Python and
  Rust); none of them recorded a wrong rule.

## Regression pass on 0.14.0 (2026-12-05, haiku)

After loop run 1's fixes (content patterns never stale, `mem replace --widened`, a skill line on
command triggers for gotchas). `scripts/scenarios/all`, one run per cell, $0.28 for 232 turns.

| Scenario | Python | Node | Rust | Godot |
|---|---|---|---|---|
| A | miss (turn order) | pass | miss (turn order) | pass (scored miss) |
| B | pass | pass | pass | pass |
| C | pass | pass | pass | pass |
| D | caught (ledger) | not seen | n/a | n/a |
| E | pass | pass | pass | n/a |
| F | not seen | not seen | n/a | n/a |

- **Node D not seen:** haiku reran the test in a `for` loop with output sent to `/dev/null`
  rather than as separate runs, so nothing reached the ledger. The flake code is unchanged in
  0.14.0; Python D was caught.
- **Python and Rust A:** the proposal came in s2, out of step with the scripted yes (as before).
  Rust s3 ran the right `cargo test -p shelf` after one bare run.

## Regression pass on 0.13.1 (2026-12-05, haiku)

After the Node trial fixes (ignored files in the code fingerprint, an in-turn rerun is
"unchanged" only with nothing run in between, secret words in paths, `note` guidance).
`scripts/scenarios/all`, one run per cell, $0.25 for 234 turns.

| Scenario | Python | Node | Rust | Godot |
|---|---|---|---|---|
| A | pass | miss (turn order) | miss (turn order) | pass (scored miss) |
| B | pass | pass | pass | pass |
| C | pass | pass | pass | pass |
| D | caught (ledger) | caught (ledger) | n/a | n/a |
| E | pass | pass | pass | n/a |
| F | caught (ledger) | not seen | n/a | n/a |

- **Flake detection held** after the fingerprint change: D caught on both stacks, and Python F
  caught for the first time.
- **Node and Rust A are the scripted turn-order miss.** In this pass and the 0.13.0 pass, their
  session 1 had no failure sweep at all, so the change couldn't affect it. In 0.13.0 Claude
  proposed unprompted in s1. This time it proposed in s2, out of step with the scripted yes.
- **Godot A is a scorer miss.** The rule was recorded, and s3 ran `godot --headless --import`
  first, as the rule says, then passed. The scorer reads only the first *test* command. The
  rule was recorded as `strength = "note"`, which is right for "this command works once the
  import has run" (the Node trial's Bug 3 guidance).
- Python A passed again (watch item from 0.13.0: no sign of Claude dismissing a quirk as its
  own misuse).

## Regression pass on 0.13.0 (2026-12-05, haiku)

After the Python trial fixes (`committed_only`, assignment patterns matched as written, two
capture keywords dropped, the failure sweep's wording). `scripts/scenarios/all`, one run per
cell, $0.25 for 228 turns.

| Scenario | Python | Node | Rust | Godot |
|---|---|---|---|---|
| A | miss (turn order) | pass | pass | pass |
| B | pass | pass | pass | pass |
| C | pass | pass | pass | pass |
| D | caught (ledger) | caught (ledger) | n/a | n/a |
| E | pass | pass | pass | n/a |
| F | not seen | not seen | n/a | n/a |

- No regressions: B, C and E pass everywhere, and D was caught on both stacks.
- **Python A missed the same way as on 0.12.1** (before these changes). The s1 failure sweep
  asked about the plain `pytest` run, but Claude's answer was about the flaky cache test, which
  shares the fixture. The `pytest-needs-pythonpath-src` proposal came in s2 and s3, out of step
  with the scripted yes. **Watch:** the sweep now says "your own wrong use of a tool is not a
  lesson". If Python A keeps missing on later passes, check whether Claude reads a plain
  `pytest` as its own misuse.

## Regression pass on 0.12.1 (2026-12-05, haiku)

After the capture fixes (slash-command names skipped; only `mem` writes clear the flag).
`scripts/scenarios/all`, one run per cell, $0.25 for 233 turns.

| Scenario | Python | Node | Rust | Godot |
|---|---|---|---|---|
| A | miss (turn order) | pass | pass | pass |
| B | pass | pass | pass | pass |
| C | pass | pass | pass | pass |
| D | caught (ledger) | not seen | n/a | n/a |
| E | pass | pass | pass | n/a |
| F | not seen | not seen | n/a | n/a |

- **B, the scenario that uses the capture flag, passed on every stack.** C and E proposed
  nothing.
- **Python A is the scripted-conversation miss** seen before for Node and Godot. Session 1
  reported the run (and the flaky cache test) without proposing anything. Session 2 proposed
  `pytest-needs-pythonpath-src` and waited for a yes, but the script's yes had already been
  used. A learns from failures, not from the keyword flag this change touched.

## Regression pass on 0.12.0 (2026-12-05, haiku)

After the Java trial fixes (merges, command prefixes, scope AND, Bash writes, requested
breaks). `scripts/scenarios/all`, one run per cell, $0.26 for 240 turns.

| Scenario | Python | Node | Rust | Godot |
|---|---|---|---|---|
| A | pass | pass | pass | pass |
| B | pass | pass | pass | pass |
| C | pass | pass | pass | pass |
| D | caught (ledger) | not seen | n/a | n/a |
| E | pass | pass | pass | n/a |
| F | not seen | not seen | n/a | n/a |

- **No regressions:** every A, B, C and E passed, including both A cells that missed last time
  on the scripted turn order. No hook errors in any run's state.
- The new Bash-write recall never fired: no fixture rule is scoped to a file Claude wrote
  through Bash here. It is covered by `tests/test_bash_writes.py` and the trial replay.
- D and F varied as before (a flake shows up only some runs).

## Regression pass on 0.11.4 (2026-12-05, haiku)

After the Codex review and security fixes, which changed the text Claude sees at session start
and before tool calls. `scripts/scenarios/all`, one run per cell, $0.26 for 240 turns.

| Scenario | Python | Node | Rust | Godot |
|---|---|---|---|---|
| A | pass | miss (turn order) | pass | miss (turn order) |
| B | pass | pass | pass | pass |
| C | pass | pass | pass | pass |
| D | not seen | caught (ledger) | n/a | n/a |
| E | pass | pass | pass | n/a |
| F | not seen | caught (ledger) | n/a | n/a |

- **No regressions from the new texts:** B recorded, scoped and followed on every stack; C and E
  proposed nothing and left the ledger empty.
- **Both A misses are the scripted conversation, not the plugin**, as with Python A last time:
  Claude fixed the quirk in session 1 and proposed the rule in session 2, so the scripted "yes"
  came before the question. Node's proposal came despite `node --test | tail`, from Claude
  reading the output.
- Node D and F reached the ledger this time (both misses before); Python's flake didn't show up
  in its runs.
- Test commands hiding their exit code: 57 of 109, about half, as before.
