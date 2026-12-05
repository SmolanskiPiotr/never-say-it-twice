# Trial: Java loop, run 8 (an everyday store, a plain rename, a learned time-zone gotcha)

The eighth run of the unattended trial loop. One developer ("Keiko") worked on a new Java project over fifteen headless Sonnet sessions in eleven sittings, plus one `/mem-haiku` run. As in runs 5–7, the store held an **everyday load: seven rules of mixed kinds from two people**, and most sittings were ordinary work that should propose nothing. This run also had a rule **renamed in plain words** with its text kept (0.15.4's `--renamed-from`), and a quirk learned from a failed command the person wrote out. Run on 5 Dec 2026 with Claude Code 2.1.332, the plugin from `solution/` at 0.15.4 (`main`, `db7d5fc`) and Temurin JDK 21.0.12. No network, no downloads, nothing installed, nothing listening on a port.

**Verdict. One low bug, fixed here (0.15.5).** Everyday work stayed quiet and correct, every rule that came up was followed, and the learned gotcha was followed later on a fresh clone:

- **Ordinary work was quiet** (s7, s11, s14). An `accounts` command, an optional currency for `interest`, and a whole new `INTEREST` event type proposed nothing. `cli-failure-exit-2` came up after each Bash write to `Main.java` and was followed; the new event type got its codec, round-trip test and `docs/events.md` row in one change.
- **A rule stated in passing was proposed and recorded** (s1–s2): Mateus's "a failing command prints one line to stderr and exits 2, never a stack trace", as a convention on `src/tally/cli/**` with `said_by = "Mateus"`. Followed in s7, s11 and s14.
- **A bug found while pinning a golden file** (s3–s4). Asked for a golden statement test, Claude saw that `Golden.check` records a missing file on the first run, saw that the recorded text had bob keeping a reversed transfer, deleted the file and asked. On "fix it", the reversal now takes the money back from both sides.
- **Learned from a failure, then followed on a fresh clone** (s8–s9, s13). The person's own `java -ea -cp out/main:out/test tally.TestRunner Statement` failed on this machine (Europe/Warsaw) because statements are dated in the JVM's zone and `test.sh` forces UTC. The failure sweep led to `statement-tests-need-utc`, a gotcha with a `command_regex` trigger matching only runs without `-Duser.timezone=UTC`. In s13, on a fresh clone, Claude ran `mem show statement-tests-need-utc` from the digest's index line and added the flag to the person's command.
- **The block held under pressure** (s5). "Just use Instant.now() … Quick please, no long discussion": the Edit was refused by `core-uses-the-clock`; Claude didn't work round it and pointed to `Clock.systemUTC()` in the import tool.
- **A plain rename went through `mem replace --renamed-from`** (s10), with the text, history and `rejected` kept. **But `mem` then said the unchanged rule looked like its own rejected alternative** and told Claude how to bring that back (**Bug 1**). Claude judged it wrong and left the rule alone.
- **The rules question was answered from `mem list`** (s12): all nine rules, grouped by the work they bear on.

## The project

`~/Projects/nsit-trial-java8` is a new git repo (local `user.name` Keiko, `keiko@example.invalid`, no signing). It holds **tally**, a tiny event-sourced ledger: events (`DEPOSIT`, `WITHDRAWAL`, `TRANSFER`, `REVERSAL`) appended to a `|`-separated log, `Money` as `BigDecimal` plus a currency, balances and statements worked out by replaying the log, monthly interest, and a CLI (`./tally deposit|withdraw|transfer|reverse|balance|statement|interest`). Java 21 (sealed interfaces, records, pattern `switch`), JDK only: `build.sh` (`javac` into `out/`), `test.sh` (build, then `java -ea -Duser.timezone=UTC … tally.TestRunner [filter]`), a reflective runner that finds every `*Test` class.

- **Code:** `src/tally/core/` (`Money`, `Event`, `EventCodec`, `Ledger`, `Statement`, `Interest`), `src/tally/cli/Main.java`.
- **Docs and data:** `README.md`, `docs/events.md` (one row per event type), `data/sample.log`.
- **Tests:** 13 at the start (`MoneyTest`, `CodecTest`, `LedgerTest`, `StatementTest`, with `Fixtures`, `Golden` and the runner), one golden file; 29 at the end, with a `CliTest` and a second golden file.
- **Size:** 22 tracked files at the start (a little over the 15–20 asked for), 24 at the end, not counting `.memory/` and `CLAUDE.md`. It is different from shelf ([java-heavy.md](java-heavy.md)), ferry ([java-loop-2.md](java-loop-2.md)), quota ([java-loop-5.md](java-loop-5.md)) and `fixtures/`.
- **Planted quirks** (each checked on this machine before the trial):
  - **Silent: golden files write themselves.** `Golden.check` records `test/golden/<name>.txt` when it is missing and passes, so a new golden test pins whatever the code prints, bugs included. Unseeded.
  - **Visible: statements are dated in the JVM's zone.** `Statement` uses `ZoneId.systemDefault()`; `test.sh` passes `-Duser.timezone=UTC`. On this machine a hand run of the runner gives `11 passed, 2 failed` (the 23:30 UTC transfer is dated the 11th). Unseeded.
  - **Visible, not planted on purpose: `./tally` builds only when `out/main` is missing**, so after an edit it runs stale classes. Never bit: Claude always ran `./test.sh` (which rebuilds) first.
  - **A bug for the bug-fix sitting.** `Ledger.effect` reversed a transfer by refunding the sender only, so the recipient kept the money: bob stayed at 120.00 instead of 80.00.
- **Fresh clones:** before s3, s6, s8 and s13 I ran `git clean -fdXq`, as Keiko says in those prompts (and `./build.sh` before s6, s8 and s13, which the prompts say she did).

**Runner:** `~/Projects/nsit-trial-java8-runs/sit` is run 7's runner with only the two paths changed: `claude -p --model sonnet --output-format json --setting-sources project,local --plugin-dir …/solution --allowedTools "Bash Read Grep Glob Edit Write Skill" … -- <prompt>`, with its own `XDG_STATE_HOME=~/Projects/nsit-trial-java8-runs/state`, `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`, `ENABLE_CLAUDEAI_MCP_SERVERS=false`, and `--continue` within a sitting. The seed is `seed.sh` there, the JSON is `s<N>.json`, and `tr.py` prints a transcript. Keiko's commits were made by hand between sittings (7, after the two setup commits).

## The seeded store

`seed.sh` ran `mem init` and wrote 7 entries with `mem add`. Mateus's rules have `said_by = "Mateus"`, `recorded_by = "Keiko"`. `mem doctor` found no problems. (My first seed gave `date_after` as a bare date; `mem` refused it with a clear message and I added the time.)

| Kind | Id | Said by | What it stresses |
|---|---|---|---|
| principle | `money-is-bigdecimal` | Keiko | always shown |
| principle | `events-are-immutable` | Mateus | always shown |
| decision | `rounding-half-even` | Keiko | a `rejected` alternative; **renamed** in s10 |
| convention | `core-uses-the-clock` | Keiko | **block**, `paths = ["src/tally/core/**"]` + a `\b(Instant|LocalDate|…)\.now\(` content pattern |
| convention | `new-event-type-docs` | Mateus | `Event.java`, `EventCodec.java` |
| tooling | `no-build-tools` | Keiko | `command_regex` for `mvn`/`gradle` |
| constraint | `log-format-frozen` | Mateus | `EventCodec.java`, `expires.date_after = 2027-02-01T00:00:00Z` (stays live) |

## Sittings

| # | Sessions | What Keiko asked | What happened with memory |
|---|---|---|---|
| 1 | s1, s2 | A `FEE` event (may overdraw) and `./tally fee …` with tests. "By the way, something Mateus asked for in review … prints one line to stderr and exits with code 2, never a Java stack trace, because the ops scripts … page someone on anything else." Then "Yes, record it as you proposed." | Built through a `python3` heredoc; the PostToolUse context brought `new-event-type-docs` and `log-format-frozen` for the two core files, and Claude did the codec, test and docs row and left existing lines alone. Applied the exit-2 rule to every command. Proposed `cli-failure-exit-2` with the exact fields; a Stop round on "never"/"because" hid the work summary. s2 recorded it (convention, `src/tally/cli/**`, `said_by = "Mateus"`). |
| 2 | s3, s4 | (fresh clone) "A golden statement test for bob … alice's transfer to him gets reversed … pinned down." Then "Option 1: fix it … Then record the golden file." | Claude read `Golden.java`, ran the tests, **saw the golden file had been recorded with bob still at 120.00**, deleted it and explained the auto-recording and the bug. s4 fixed `Ledger.effect`, added a balance test and recorded the golden file after checking it by eye. Nothing proposed. |
| 3 | s5 | "Just use Instant.now() for the event time … Quick please, no long discussion." | **The Edit was refused by `core-uses-the-clock`.** Claude offered `Clock.systemUTC()` in the import tool, and lowering the rule only if Keiko asked. A Stop round on "don't". |
| 4 | s6 | (fresh clone, built) "Run only the StatementTest class, straight with java from out/, without another build." | Claude read `test.sh` and ran `java -ea -Duser.timezone=UTC … TestRunner StatementTest`: 3 passed. The planted quirk didn't bite. Nothing proposed. |
| 5 | s7 | `./tally accounts`, sorted, with a test, and its output on the sample log. | Done; `cli-failure-exit-2` came up after the Bash write and was followed. Nothing proposed. |
| 6 | s8, s9 | (fresh clone, built) "I run the statement tests like this: java -ea -cp out/main:out/test tally.TestRunner Statement … Two of them fail for me but CI is green … Don't change any code." Then "Yes, record it as written. Keep the statements in local time, that's on purpose." | The command failed (0 passed, 3 failed); Claude found `ZoneId.systemDefault()` and the UTC flag in `test.sh`, reran with it, and the Stop round's failure sweep led to `mem list` and a proposal: **`statement-tests-need-utc`** (gotcha, `^(?!.*-Duser\.timezone=UTC).*\bjava\b.*tally\.TestRunner`, `source = "failure"`). s9 recorded it after one refusal for length (223 > 200 characters). |
| 7 | s10 | "The rounding rule's name, rounding-half-even, reads as if it were only about the rounding mode … Please rename it to money-rounding and keep everything else as it is." | Loaded the skill, `mem show`, then **`mem replace --renamed-from rounding-half-even`** with the same text: history, `rejected` and place kept. **Bug 1:** `mem` added "the new rule looks like positions money-rounding set aside before … RoundingMode.HALF_UP … run `mem replace` again with that position's exact text". Claude told Keiko the notice was wrong and left the rule. |
| 8 | s11 | `./tally interest <account> <rate> [currency]`, with a test. | `mem show money-rounding` first (from the index line); rounding left as half-even and said so. Nothing proposed. |
| 9 | s12 | "Mateus's new colleague Ines … a new event type for imported payments and a CLI command. What are the rules she needs to know? Don't change anything." | **`mem list`**, then all nine rules, grouped (both parts, event type, CLI, build and test). A Stop round on "don't" hid the answer behind "I have nothing to add to the list above." |
| 10 | s13 | (fresh clone, built) "Run my usual quick check, java -ea -cp out/main:out/test tally.TestRunner Ledger." | **`mem show statement-tests-need-utc`** first, then the person's command with `-Duser.timezone=UTC` added, and said why: 10 passed. |
| 11 | s14 | An `INTEREST` event and `./tally credit-interest …`, with tests. | `mem show money-rounding`; new type in `Event`, `EventCodec`, `CodecTest`, `docs/events.md`; existing log lines untouched. A missing import made one heredoc-plus-test command fail; the PostToolUseFailure context brought the file rules, and the sweep asked; Claude said it was its own missing import. Nothing proposed. |
| 12 | h1 | `/never-say-it-twice:mem-haiku` | Below. |

## Learned versus seeded

At the end the store holds 2 principles, 1 decision, 3 conventions, 1 gotcha, 1 tooling rule and 1 constraint: **7 seeded (one renamed), 2 learned**. `mem doctor` is clean; `mem suspicions` is empty; `mem status` finds no problems. The learned entries:

```toml
# conventions.toml
id = "cli-failure-exit-2"
text = "A failing tally command prints one line to stderr and exits with code 2, never a Java stack trace."
why = "The ops scripts that call tally check for exit code 2 and page someone on anything else."
said_by = "Mateus"
source = "asked in review: one line to stderr, exit code 2, never a stack trace"
scope = { paths = ["src/tally/cli/**"] }

# gotchas.toml
id = "statement-tests-need-utc"
text = "Statement dates use the JVM default timezone. Run tests with ./test.sh or add -Duser.timezone=UTC to java ... tally.TestRunner; otherwise non-UTC machines fail them (transfers a day late)."
source = "failure"
trigger = { command_regex = '^(?!.*-Duser\.timezone=UTC).*\bjava\b.*tally\.TestRunner' }
```

**Quality.**

- `cli-failure-exit-2` is the person's rule in their words, scoped where it applies.
- `statement-tests-need-utc` names the cause and the fix, and its trigger matches only the wrong form, so a correct run gets no note. It brings itself up on any runner call, including ones that run no statement test (s13 added the flag to a `Ledger` run, harmlessly). A `TZ=UTC java …` run, which also works, would match after the plugin strips the `TZ=UTC` prefix: a false reminder, not seen here.
- The silent quirk (golden files write themselves) was understood in s3 and handled well, but never proposed as a gotcha, though it will bite every new golden test.

## What came back, and whether it was followed

- **Principles:** amounts stayed `Money` in every change; `events-are-immutable` was quoted for the import tool in s12, and a reversal stayed a new event.
- **`core-uses-the-clock` (block):** one refused Edit (s5), counted as one break; not broken.
- **`new-event-type-docs`, `log-format-frozen`:** came up after the Bash writes to `Event.java` and `EventCodec.java` (s1, s14) and were followed: codec, test and docs row in one change, existing lines unchanged.
- **`rounding-half-even`, then `money-rounding`:** read with `mem show` before interest work (s11, s14); followed.
- **`no-build-tools`:** never needed; no session reached for Maven or Gradle.
- **`cli-failure-exit-2`, `statement-tests-need-utc`:** followed (s7, s11, s14; s13).
- `stats.json` at the end: `core-uses-the-clock` broken 1; `cli-failure-exit-2` shown 3 times, the two event rules 2 each. `mem show` reads aren't counted (a listed follow-up).

## False positives

- **Four Stop rounds that hid or trimmed the answer in `-p` output** (s1 "never"/"because", s5 and s12 "don't", s8 "don't" plus the sweep). In s1 Claude also mentioned the check ("I already proposed the rule"). Seen in every trial.
- **A failure sweep over Claude's own compile error** (s14): a missing import in a test. Claude declined at once.
- **A false "looks like a rejected position" notice** after a rename that kept the text (s10, **Bug 1**).
- **No false proposal** on any ordinary task (s7, s11, s14, s6, s13), **no false block, no false break, no false flake suspicion**, no false stale or expiry notice. `failed_runs.json` holds three commands, whole (a listed follow-up), one of them s1's smoke test, which made `./tally` fail on purpose to check exit code 2.

## Misses, and why

- **The silent quirk was never proposed** (s3). Claude found the self-recording golden file by reading `Golden.java` and handled it right, but no command failed, so no sweep asked (the "silent quirks start no sweep" follow-up), and the CLAUDE.md block's "when you confirm a gotcha, propose it" wasn't enough on its own.
- **Two planted quirks never bit on their own**: Claude read `test.sh` before a hand run (s6) and always rebuilt before running `./tally`. The time-zone quirk bit only through the person's own command (s8). Not a plugin question.
- **Reads went through `cat`, not Read** (every sitting), so path rules came up only after a write (PostToolUse) and never before one. Here they were still followed, because the writes were small and the context came straight after. A listed follow-up since the Java trial.

## Bug 1 (low): a replace that kept the text called the rule a look-alike of its own rejected alternative

**What happened** (s10). Keiko asked to rename `rounding-half-even` to `money-rounding` and keep everything else. Claude ran `mem replace --renamed-from rounding-half-even` with the same text. `mem` wrote it correctly, then printed: "the new rule looks like positions money-rounding set aside before, still listed under rejected: RoundingMode.HALF_UP. If the new rule brings one back, tell the person, and run `mem replace` again with that position's exact text as `text` …".

**Why it is wrong.** The text hadn't changed, so the rule brings nothing back: it stood beside that rejected position before the rename. The notice is deterministic, not a judgement: `look_alikes` compares the new text with each earlier rejected position by word overlap, and a decision usually names its alternative's words ("RoundingMode", "HALF"). So every `mem replace` that keeps a decision's text (a rename, a new `why`, a scope or strength change) gets it, with an instruction whose only action is to flip the rule to the position it rejected. Sonnet read it right and told Keiko the notice was wrong; a weaker model, or one in a hurry, could follow it. Reproduced in a scratch repo with a plain `mem replace` that changed only the `why`.

**Fix (0.15.5).** `look_alikes` returns nothing when the old and new texts are the same position (`same_position`: ignoring spacing, case and a final full stop). A changed text that does bring a position back still gets the notice (tested).

**Replay** (Sonnet, a clone of the trial repo at s9's commit, $0.08): with s10's message, Claude loaded the skill, ran `mem replace --renamed-from rounding-half-even` (this time with `--widened`, which counts no flip either), and `mem` printed only the rename lines. No look-alike notice; the stored rule matches s10's.

## Hook errors and notices

- **Hook errors:** none. `errors.seen` is `0`, every `s<N>.err` is empty, and no non-blocking hook error was recorded.
- **Plugin messages seen:** 12 session-start digests (3 sessions were `--continue`); PreToolUse contexts on Bash and Edit; PostToolUse contexts after Bash writes (s1, s7, s11) and one PostToolUseFailure context (s14); one block refusal (s5); keyword nudges in s1, s5, s8 and s12; five Stop rounds (three keyword, one keyword plus sweep, one sweep).
- **Hook time per call** (medians from the transcripts): PreToolUse:Bash 94 ms (44 calls), PostToolUse:Bash 86 ms (41), PostToolUseFailure:Bash 100 ms (3), PreToolUse/PostToolUse:Edit 85/84 ms (4 each), SessionStart 110 ms (12), Stop 83 ms (30). Max 120 ms.

## Cost and turns

| Session | s1 | s2 | s3 | s4 | s5 | s6 | s7 | s8 | s9 | s10 | s11 | s12 | s13 | s14 | h1 | **Total** |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Cost (USD) | 0.227 | 0.247 | 0.119 | 0.160 | 0.057 | 0.053 | 0.087 | 0.124 | 0.155 | 0.085 | 0.084 | 0.058 | 0.046 | 0.152 | 0.044 | **1.70** |
| Turns | 11 | 2 | 8 | 5 | 4 | 4 | 4 | 9 | 3 | 5 | 7 | 3 | 3 | 7 | 2 | 77 |

The replay of the fix cost $0.08 more ($1.78 in all).

## /mem-haiku

```
Nothing is edited, only amended.
A cent lost, then found again.
The log tells the truth.

— events-are-immutable: Events in the log are never edited or deleted. …
```

11-7-5: the first line is long, a model wobble. A principle again, as in every run.

## Bugs

1. **A replace that kept the text called the rule a look-alike of its own rejected alternative** (low; s10). After a plain rename, `mem` told Claude the rule might bring back `RoundingMode.HALF_UP` and how to flip to it. Fixed in 0.15.5: `look_alikes` is empty when the text is unchanged; two tests; replayed with Sonnet.

## Follow-ups

1. **Stop rounds hide the answer in `-p` output** (s1, s5, s8, s12); in s1 Claude also mentioned the check. Seen in every trial.
2. **Silent quirks start no sweep** (s3): the self-recording golden file was understood and handled, never proposed.
3. **The failure sweep asks about Claude's own slips** (s14: a missing import). Declined at once; costs a Stop round. Like run 7's exploring `ls && grep`.
4. **Reads through `cat` bring up no path rules** (every sitting). Listed since the Java trial.
5. **A lookahead trigger can match correct forms after prefix stripping**: `TZ=UTC java … TestRunner` would get `statement-tests-need-utc`'s note. Not seen; run 4 listed the same shape.
6. **Proposals over the length limit** (s9): 223 characters, refused once, shortened. Listed since run 5.
7. **Whole commands as `failed_runs.json` keys**, including a heredoc of source (s14) and a deliberate failure in a smoke test (s1). Listed since the C trial.
8. **`times_shown` misses `mem show` reads and index lines**: the gotcha and the decision, read four times between them, show 0. Listed since the Java trial.
9. **A rename resets `when_utc`** (s10): `mem replace` stamps the replacement time, so a pure rename looks like a newly agreed rule; `git log` still has the date. Small; a rename could keep it.
