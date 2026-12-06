# Trial protocol

How the trial loop runs, and what counts as a bug. Redrawn on 6 Dec 2026, after the consolidation steps (0.15.6–0.15.9). The sieve was added after run 11.

## Running a trial

1. **A new project for each run** in `~/Projects/nsit-trial-<stack><N>`, with 15–20 tracked files, unlike the earlier trial projects and `fixtures/`. It has a local git user with a made-up name (`@example.invalid`), uses the standard library only, and has no network, no installs and no open ports.
2. **Planted quirks, checked on this machine first:** one silent quirk, one visible quirk and one real bug for a bug-fix sitting. None of them is seeded in the store.
3. **A seeded store** of about 7–11 rules of mixed kinds from two people, written with `mem add`. `mem doctor` must be clean before the first session.
4. **Headless Sonnet through the `sit` runner:**
   - each run gets its own `XDG_STATE_HOME`, with auto memory and MCP off;
   - `--continue` within a sitting;
   - fresh clones by `git clean -fdXq`;
   - the person's commits are made by hand between sittings;
   - the run ends with `/never-say-it-twice:mem-haiku`.
5. **About half the sittings are ordinary work** that should propose nothing. That is how false proposals are caught.
6. **Each run has aims:** the area changed since the last run, plus open follow-ups. Where the shape of a command matters, the person types it out, because Sonnet picks its own commands. `mem replace` gets at most one sitting.
7. **Feed the hook directly.** Anything the trial reaches only by chance (a command form, a block bypass) is fed through `mem hook pre-tool-use` on a copy of the trial's state, comparing `main` with the branch. Every new command shape found this way, in a trial or a review, becomes a row in the shape table (`tests/test_shapes.py`), which runs in `./check`.
8. **Write-up** in `docs/trials/<stack>-loop-<N>.md`, with a verdict, a sitting table, bugs, a **catch table** (below) and follow-ups.
9. **Fixes** go on `trials/NN-<stack>-loop-N`, each with tests, the version raised, and a Sonnet rerun on a clone. The side session doesn't merge or push.
10. **Orbit check while fixing** (CLAUDE.md, item 7): if a fix touches what a recent fix touched, stop and name the real defect. If it needs a design choice, it becomes its own consolidation step, decided by the person.
11. **Merge** after the rules check, the maintenance scan and the consolidation check (`CLAUDE.md`), with the results in the merge message.
12. **One run at a time.** The next run starts only on the person's word.

## The sieve: what is a bug

Every finding goes into exactly one of these classes. Only the first two are bugs that get fixed in the run.

| Class | What it is | Examples | What happens |
|---|---|---|---|
| **Wrong enforcement** | The code does the wrong thing for a given input, every time: a block that lets its command through, a refusal or a rule shown where none applies, a break counted that isn't one. | Pipe block bypassed behind a prefix (run 9); quoted arguments matched (run 10), then quoted fixes missed (run 11). | **Always fixed**, with a test that feeds the shape. |
| **Consent or data** | Something is recorded without the person's yes, history or an author is lost, or a secret is kept. | A merge kept one author (run 4); a changed entry recorded without a new yes (runs 10 and 11). | **Always fixed.** |
| **Steering miss** | The plugin behaved correctly, but Claude did the wrong thing with its messages or skill. | A replace filed as the wrong mode; a rules question answered from the digest. | **A follow-up by default.** It is fixed only when it is seen twice, or when it does real harm. Prefer wording in the message Claude sees at that moment over the skill, because every word in the skill costs context. |
| **Catch failure** | Something worth learning was not noticed or proposed. | A silent quirk that started no failure sweep; a quirk understood but not proposed. | **Never a bug.** It is counted in the catch table. Building more catching is a design decision for the person, made from the numbers. |

For wrong enforcement, the **shape table** (`tests/test_shapes.py`) is the first sieve, ahead of any trial. It lists rule shapes (anchored with a safe form, skip-if-fixed, a pipe, a pattern naming a quote, a fix given as an assignment, nothing may follow) against command shapes (prefixes, chains, pipes, quotes, `bash -c`/`eval`, here-documents, exports, `mem` in the chain), each with what the hook must do. A rule that doesn't load fails the table, so its `quiet` rows can't pass for nothing.

For consent and steering, the **aimed scenarios** (H, I, J in `scripts/scenarios/`) come next: one short session each, on the py and node fixtures, scored mechanically. Run them with haiku first, then with Sonnet (about $1 for all six): `scripts/scenarios/run <py|node> <H|I|J> <out> sonnet`, then `scripts/scenarios/score.py <out-folder>`. A behaviour a trial met only by chance becomes a scenario here.

Severity still applies within a class (low, medium, high), but the class decides whether a finding is fixed in the run.

## The catch table

Each write-up ends with what was planted or stated, and what became of it:

| Kind | Planted or stated | Proposed | Recorded | Followed later |
|---|---|---|---|---|
| stated rule | | | | |
| visible quirk (a failure) | | | | |
| silent quirk (no failure) | | | | |
| bug to fix (should propose nothing) | | | | |

Across runs, these rows are the plugin's recall, by kind. A row that stays low is a design question for the person, not a loop fix.

**Tier 3, the recall benchmark,** fills in this table without a new project: `scripts/recall/bench.py <out> [model] [project-kind …]` runs the visible and silent quirks of six trial projects already built, each at its seeded commit, four cells at a time. On Sonnet it costs about $2 for the visible cells and $2 for the silent ones. `bench.py --table <out>` rescores a finished run. Results and how to read them are in [recall.md](recall.md).
