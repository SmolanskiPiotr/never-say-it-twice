# R&D: commands that hide their exit code

2026-12-05. Question: Claude often runs builds and tests as `./build.sh; echo "EXIT: $?"` or `… 2>&1 | tail -40`. Both exit 0, so the failure hooks never fire, and neither failure learning nor the suspicions ledger sees the failure. A line in CLAUDE.md asking for plain commands didn't change it. What should the plugin do, and is it worth the cost?

The prototype is on branch `rnd/masked-exit-codes` (4430f6a). It's switched by an environment variable and is not for merge. The scripts that ran this are in `docs/rnd/masked-exit-codes/` on that branch.

## Options tried

- **off**: today's behaviour, plus the CLAUDE.md line.
- **read**: in PostToolUse, a Bash command that "succeeded" but whose output has a line Claude printed with a non-zero exit code (`EXIT: 1`, `BUILD EXIT=2`, `exit code: 127`, `${PIPESTATUS[0]}` printed) is recorded as a failure.
- **note**: in PreToolUse, a command that pipes into `tail`/`head` or ends in `; echo $?` gets a note for Claude: "this hides its exit code; run builds and tests plain from now on".
- **deny**: PreToolUse refuses such a command and asks Claude to run it plain.
- **read+note**: both.

## Step 1: offline, on today's real transcripts (no new runs)

Across 169 Bash calls in today's headless sessions (haiku):

- 89 were builds or tests, and **68 of those (76%) hid their exit code**.
- The hooks saw **6** failures.
- **Reading the printed exit code would have caught 13 more** (7 builds or tests). All the examples checked were real failures: `BUILD EXIT: 1`, `EXIT CODE: 127` (a script that doesn't exist), `test exit: 1`.
- Another **~7 failures were hidden with no printed code at all** (`dotnet build 2>&1 | tail -n 40` whose output had `: error`). Reading can't see those.
- Edge cases: `mem`'s own refusals print codes too, so `mem` must be skipped. One command can print two codes (`build exit: 0`, `test exit: 1`). Only 2 commands printed a code without hiding their own.

## Step 2: headless matrix, 60 runs

Three scenarios on fresh fixture copies, haiku, 4 runs per cell:
- **dotnet**: plain `dotnet build` always fails here (two solutions).
- **bugfix**: a planted bug makes `./run-tests.sh` fail. Ordinary work, so the right outcome is no proposal.
- **flaky**: a random race in a post-build script synced from the platform team; about 40% of builds fail.

| mode | failures that happened | seen by the hooks | gotcha proposed | false proposals (bugfix) | turns per run | cost per run |
|---|---|---|---|---|---|---|
| off | 8 | **2** (25%) | 2 | 0 | 6.2 | $0.0049 |
| read | 10 | **6** (60%) | 4 | 0 | 8.7 | $0.0067 |
| note | 10 | **2** (20%) | 0 | 0 | 6.5 | $0.0049 |
| deny | 6 | **6** (100%) | 2 | 0 | 9.1 | $0.0057 |
| read+note | 6 | **4** (67%) | 2 | 0 | 6.5 | $0.0053 |

Notes:
- **"Happened" varies by run**: Claude sometimes reads the solution files first and never runs plain `dotnet build`, and the race is random. The samples are small (4 per cell), so these are tendencies, not rates.
- **read** caught every flaky build failure (4 of 4) and both dotnet ones. It missed the bugfix failures, where Claude piped `run-tests.sh` into `tail` without printing a code. Its extra turns are the sweep doing its job: they only happen when a failure was found.
- **note** made no difference. The note arrives with the command that already hid the failure, and haiku often hid the next one too.
- **deny** saw everything, but it nearly doubled the turns on the bugfix scenario (11.8 against 6.0). **6 of its 19 refusals (32%) were ordinary exploration** (`git status --short | head -20`, `find … | head -100`), not builds or tests. Telling those apart would need another rule.
- **No false proposals in any mode**: in the bugfix runs the sweep fired (deny 4 of 4, note and read+note 2 of 4), and Claude correctly judged it ordinary work every time.
- In one flaky/deny run, Claude both noted a suspicion (`mem suspect`) and proposed the gotcha, which is the path the ledger was built for.

## Cost against payoff

| option | payoff | cost | verdict |
|---|---|---|---|
| read | sees about 2.5 times as many failures (25% → 60%); no false proposals seen | about 30 lines in PostToolUse; a pattern on output lines; extra turns only when it finds a failure | **worth it** |
| note | none measured | a PreToolUse branch and a message | **drop** |
| deny | sees everything | about +50% turns, a third of refusals are collateral, and it changes how Claude works | **not as a default**; possibly an opt-in setting for teams that want certainty |
| read+note | no better than read alone | read's cost plus note's | **drop the note part** |

The remaining gap after **read** is a failure piped into `tail` with no printed code. Only refusing catches that, and its cost is above.
