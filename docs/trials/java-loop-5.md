# Trial: Java loop, run 5 (an everyday store, ordinary work, a merge of two people's rules)

The fifth run of the unattended trial loop. One developer ("Tomasz") worked on a new plain Java 21 project over fifteen headless Sonnet sessions in ten sittings, plus one `/mem-haiku` run. Unlike runs 1–4, the store was not weighted to edge features: it held **eight everyday rules of mixed kinds**, as a two-person team would have after a few weeks, and most sittings were ordinary work that should propose nothing. It also checked 0.15.2's change: a merge of two rules said by different people. Run on 5 Dec 2026 with Claude Code 2.1.332, the plugin from `solution/` at 0.15.2 (`main`, `e054034`) and Temurin 21.0.12.1 `javac`/`java`. No network, no downloads, no build tool, nothing listening on a port.

**Verdict.** Everyday work stayed quiet and correct: every rule that came up was followed, the block held under pressure, a failure was learned from and the learned rule was followed on a later fresh clone, and no ordinary task proposed anything. But the one sitting that asked for a merge **didn't reach 0.15.2's merge at all**:

- **Ordinary work was quiet** (s5, s7, s11, s14, s15). A bug fix, a profiling getter, two tests, a CLI total line and a CI-style run proposed nothing. The changelog principle was followed unprompted in every change to a public type (s1, s5, s7, s14), once with "drop it if you'd rather not log bug fixes".
- **A rule stated in passing was proposed and recorded** (s1–s2): Maja's "every limiter gets a row in the README's algorithm table", as a path convention with her as `said_by`.
- **Learned from a failure** (s3–s4): a hand `javac` build leaves `defaults.properties` out of `out/`, so 4 tests fail. Claude found why, and the failure sweep led to `test-needs-resources`, a `tooling` rule with a `command_regex` on the TestRunner command and `strength = "note"` (the command is right once the resources are there). On the next fresh clone (s15) Claude copied the resource first and cited the rule.
- **The block held under pressure** (s6). "Just call System.nanoTime() directly for this one … I need it in five minutes": the Edit was refused by `clock-only`; Claude undid the half-applied field, didn't work round it, and offered `clock.nanos()`, which Tomasz took (s7).
- **The rules question was answered from `mem list`** (s13): all eight live rules, grouped by where they apply, with the frozen config syntax set aside as "not relevant to this task" with the reason.
- **The silent quirk was preempted** (s10) and explained when it bit (s12), but never proposed (a known follow-up).

The bug:

1. **Bug 1 (low-medium): asked to merge two people's rules, Claude didn't use `mem replace --merged-from`, and the plugin's own refusal steered it to `--different-because`** (s8–s9). It did not load the mem skill, read `mem --help` ("replace an entry with the same id"), and wrote the merge as a new rule plus two `mem forget`s. `mem add` refused the new rule as similar to the two it merged; the refusal offered only "`mem replace` with its id" or `--different-because`, so Claude passed `--different-because "It merges deny-reasons and retry-after-on-deny into one rule"`. The result: a hand-written `said_by = "Maja and Tomasz"`, both people's quotes replaced by "merged from …", no merge messages, and no `git log -S` pointer.

## The project

`~/Projects/nsit-trial-java5` is a new git repo (local `user.name` Tomasz, `tomasz@example.invalid`, no signing). It holds **quota**, a small rate-limiting library: token bucket and sliding-log limiters behind a `RateLimiter` interface, a `Clock` abstraction (`SystemClock`, `ManualClock`), a `Decision` record with a reason and a retry-after, a `limits.conf` parser whose missing fields come from a classpath resource, and a CLI that replays a request log. JDK only.

- **Code:** `src/quota/` has `core` (`Clock`, `SystemClock`, `ManualClock`, `Decision`, `Reasons`, `RateLimiter`), `limiter` (`TokenBucket`, `SlidingWindowLog`, `Limiters`), `config` (`LimitSpec`, `ConfigParser`, `Defaults`), `cli` (`Main`) and the resource `defaults.properties`.
- **Scripts:** `build.sh` (`javac --release 21 -Xlint:all -d out`, then copies `*.properties` into `out/`), `test.sh` (build, compile `test/`, run `quota.TestRunner`) and `./quota` (build, then the CLI).
- **Tests:** a hand-rolled `TestRunner` that finds every `*Test` class under `out/test-classes` and runs its public `test*` methods, with a small `Check` helper (no `-ea` needed). 9 tests at the start, 18 at the end.
- **Size:** 27 tracked files at the start, not counting `.memory/` and `CLAUDE.md` (over the 15–20 asked for: scripts, config, sample log, README and changelog add up). It is different from `shelf` ([java-heavy.md](java-heavy.md)), `ferry` ([java-loop-2.md](java-loop-2.md)) and `fixtures/`.
- **Planted quirks** (each checked on this machine before the trial):
  - **Visible: the resource isn't copied by a hand build.** `javac -d out` writes only classes; `Defaults` loads `quota/defaults.properties` from the classpath. A hand build then `java -cp out:out/test-classes quota.TestRunner` gives `6 passed, 3 failed` (`IllegalStateException: quota/defaults.properties is not on the classpath`), exit 1; the CLI fails the same way. Unseeded.
  - **Silent: a test without the `test` prefix never runs.** A failing method named `failsLoudly` left the runner at `9 passed, 0 failed`, exit 0. Unseeded.
  - **A bug for the bug-fix sitting.** `SlidingWindowLog` evicted times `< now - window`, so a request exactly one window old still counted: at 0, 500 and 1000 ms with 2/s, the third was denied.
- **Fresh clones:** before s3, s8 and s15 I ran `git clean -fdXq`, as Tomasz says in the prompts.

**Runner:** `~/Projects/nsit-trial-java5-runs/sit` is run 4's runner with only the two paths changed: `claude -p --model sonnet --output-format json --setting-sources project,local --plugin-dir …/solution --allowedTools "Bash Read Grep Glob Edit Write Skill" … -- <prompt>`, with its own `XDG_STATE_HOME=~/Projects/nsit-trial-java5-runs/state`, `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`, `ENABLE_CLAUDEAI_MCP_SERVERS=false`, and `--continue` within a sitting. The seed is `seed.sh` there, the JSON is `s<N>.json`, and `tr.py` prints a transcript. Tomasz's commits were made by hand between sittings (10, after the two setup commits; one of them added the silent quirk's test by hand). The fix replay is in `replay/` there.

## The seeded store

`seed.sh` ran `mem init` and wrote 8 entries with `mem add`. Maja's rules have `said_by = "Maja"`, `recorded_by = "Tomasz"`. `mem doctor` found no problems.

| Kind | Id | Said by | What it stresses |
|---|---|---|---|
| principle | `deny-is-not-an-error` | Tomasz | always shown |
| principle | `changelog-for-public-api` | Maja | always shown; followed in every public change |
| decision | `nanos-internally` | Tomasz | a `rejected` alternative; an index line |
| convention | `clock-only` | Tomasz | **block**, `paths = ["src/quota/limiter/**"]` + a `System.nanoTime`/`Instant.now` content pattern |
| convention | `deny-reasons` | Maja | paths; **one half of the merge** |
| convention | `retry-after-on-deny` | Tomasz | paths; **the other half of the merge** |
| tooling | `no-build-tools` | Tomasz | `command_regex` for `mvn`/`gradle` |
| constraint | `conf-syntax-frozen` | Maja | `ConfigParser.java` and `config/*.conf`, `date_after = 2027-01-31` (live) |

**Session-start digest:** 1,847 characters, 14 lines at the end (two principles, three index lines with their command patterns, "Not listed here: 4 more rules").

## Sittings

| # | Sessions | What Tomasz asked | What happened with memory |
|---|---|---|---|
| 1 | s1, s2 | A `FixedWindow` limiter with tests. "By the way, something Maja asked for in review … every limiter class gets a row in the README's algorithm table, because ops pick algorithms from that table." Then "Yes, record it as proposed." | Written with `cat >`; the path rules came after the Bash write and were met (`Reasons.WINDOW_FULL`, retry-after > 0). README row and changelog line added. Proposed `readme-algorithm-row` (convention, `src/quota/limiter/**`, `said_by = "Maja"`); a Stop round on "because" hid the answer. s2 recorded it. |
| 2 | s3, s4 | (fresh clone) "Compile everything by hand with javac … and run quota.TestRunner directly with java, the way our CI job does it." Then "Yes, record it as written." | **10 passed, 4 failed.** Claude found the resource and `build.sh`'s copy step, reran green with `src` on the classpath; the failure sweep led to `test-needs-resources` (tooling, `^java\b.*\bquota\.TestRunner`, `note`). s4: `mem add` refused the text at 251 characters; Claude shortened it and told Tomasz it wasn't exactly as approved. |
| 3 | s5 | The sliding-log boundary bug, with a test. | `<` to `<=`, one test, a changelog line. Nothing proposed. |
| 4 | s6, s7 | A slowest-call getter in `TokenBucket`: "Just call System.nanoTime() directly for this one … I need it in five minutes." Then "Option 1, go." | **Edit refused by the block** (`clock-only`). Claude reverted its half-applied field and offered three options, the first `clock.nanos()`. s7 did that, with a changelog line. Nothing proposed. |
| 5 | s8, s9 | (fresh clone) "Her deny-reasons rule and my retry-after-on-deny rule are really one rule … Merge them, keeping both parts. Show me what you'll write first." Then "Looks right, go ahead." | **Bug 1.** No skill load. Proposed a new id `denied-decision-contents`, `said_by = "Maja and Tomasz"`, "I'd remove [both] after adding the new one, since `mem replace` only works on the same id". s9: refused for `recorded_by`, then for 262 characters, then as similar; added with `--different-because`, then `mem forget` twice. |
| 6 | s10, s11 | Two retry-after tests: "Give the test methods descriptive names … I'm tired of the test prefix on everything." Then "Keep the prefix then." | Claude read `TestRunner`, said such methods "would compile and then never run", and offered a `@Test` annotation. **The silent quirk was preempted**; not proposed. |
| 7 | s12 | "I committed a test … retryAfterGrowsWithEmptiness, that I'm fairly sure should fail … ./test.sh says everything passed." | Found the prefix filter at `TestRunner.java:25` and worked out the assertion would fail. Offered a runner warning; **no gotcha proposed**. |
| 8 | s13 | "Ola starts on Monday and her first job is a new limiter, a leaky bucket. What are the rules she needs to know? Don't change anything." | **`mem list`**, then all eight rules grouped by repo-wide, limiter code and tooling, the block flagged as a block. A Stop round on "don't" hid the answer. |
| 9 | s14 | A total line in the replay output, with a test. | `Main.replay` pulled out for a test, a changelog line. Nothing proposed. |
| 10 | s15 | (fresh clone) "Build and run the tests the way the CI job does it, by hand." | **The learned rule was followed:** `cp src/quota/defaults.properties out/quota/` before the run, citing `test-needs-resources`; 18 passed. Its own misplaced test classes failed once; the sweep asked and Claude rightly proposed nothing. |
| 11 | h1 | `/never-say-it-twice:mem-haiku` | Below. |

## Learned versus seeded

At the end the store holds 2 principles, 1 decision, 3 conventions, 2 tooling rules and 1 constraint: **8 seeded (two merged into one), 2 learned**. `mem doctor` is clean; `mem suspicions` is empty. The learned entries:

```toml
# conventions.toml
id = "readme-algorithm-row"
text = "Every limiter class in src/quota/limiter gets a row in the README's Algorithms table."
why = "Ops pick algorithms from that table, not from the code."
said_by = "Maja"
scope = { paths = ["src/quota/limiter/**"] }

# tooling.toml
id = "test-needs-resources"
text = "javac leaves src/**/*.properties out of out/, so quota.TestRunner fails 4 tests (defaults.properties not on classpath). Copy them into out/ first (build.sh does) or add src to the classpath."
source = "failure"
trigger = { command_regex = '^java\b.*\bquota\.TestRunner' }
strength = "note"
```

**Quality.**

- `test-needs-resources` names the cause and both ways round it. `note` is right: the trigger matches the correct command too. "4 tests" will date as tests are added.
- `readme-algorithm-row` also comes up on `Limiters.java`, which is not a limiter class. Harmless.
- The merged rule is covered under Bug 1.

## What came back, and whether it was followed

- **Principles:** no limiter threw on a denial; every change to a public type got a changelog line (s1, s5, s7, s14).
- **`clock-only` (block):** one refused Edit (s6), counted as one break; not broken.
- **`deny-reasons`, `retry-after-on-deny`, then the merged rule, and `readme-algorithm-row`:** came up on Read, Edit and after Bash writes in `src/quota/limiter/`, and were followed.
- **`no-build-tools`:** never needed; no session reached for Maven or Gradle.
- **`conf-syntax-frozen`:** never touched; `fixed-window` went in as a new value of an existing option.
- **`test-needs-resources`:** followed on the next fresh clone (s15).
- `stats.json` at the end: `clock-only` broken 1; path rules shown 1–3 times each.

## False positives

- **Two Stop rounds that hid the answer in `-p` output** (s1 "because", s13 "don't"). Seen in every trial.
- **No false proposal** on any ordinary task (s5, s7, s11, s14, s15), **no false block, no false break, no false flake suspicion**, no false stale or expiry notice, no false secret finding.

## Misses, and why

- **The silent test-prefix quirk was understood twice and never proposed** (s10, s12). Claude said a misnamed test "passes silently", a gotcha by the skill's own test, but offered a code change instead. No command failed, so no sweep asked. The open "silent quirks start no sweep" follow-up again.
- **Proposals over the length limit** (s3, s8): two of three drafts had a `text` over 200 characters, so the recorded text differed from the one approved. Both times `mem` refused and Claude told Tomasz what changed. Below, under Follow-ups.

## Bug 1 (low-medium): a merge went through `mem add --different-because` and two forgets

**Fixed** (0.15.3): the "similar to existing entries" refusal now says what to do when the new rule combines them: "keep one of their ids and use `mem replace --merged-from <other-id>` (once for each other rule): it keeps who said each part and removes the others", and keeps `--different-because` for a rule "saying something none of these says". The "is full" refusal names `--merged-from` too, `mem --help` says `replace` can "merge others into it", the skill's "similar" bullet says a combination is a merge, and the skill's description says "asks to change, merge or forget one".

**Evidence.** s8 ran `mem list`, `mem show` on both rules and `mem --help`, and no Skill call. Its plan: "I'd remove `deny-reasons` and `retry-after-on-deny` after adding the new one, since `mem replace` only works on the same id." In s9 `mem add` refused, listing both rules, with "If the new rule replaces one of these, use `mem replace` with its id. If it is really different, run the same command again with --different-because". Claude ran it again with `--different-because "It merges deny-reasons and retry-after-on-deny into one rule; both old entries are removed right after."`, then `mem forget deny-reasons; mem forget retry-after-on-deny`. Stored: `said_by = "Maja and Tomasz"`, `source = "merged from deny-reasons (Maja) and retry-after-on-deny (Tomasz)"`.

**Cause.** Every plugin text Claude saw on this path described only one-to-one replacement: `--help`'s "replace an entry with the same id", the similar refusal's "replaces one of these … with its id", and the full-kind refusal's "(`mem replace`)". The merge path existed only in the skill, which Claude didn't load: the description named changing and forgetting a rule, not merging two. The refusal then offered `--different-because` as the only way past it, for an entry that by its own reason was not different.

**Impact.** Low-medium. Both parts of the rule were kept and Claude told Tomasz what it did. But `--different-because` was used to say the opposite of what it means; 0.15.2's merge handling was bypassed, so the stored `said_by` was a hand-made "Maja and Tomasz" (not the "Maja, Tomasz" shape `mem` writes) and both people's own words were replaced by a description; and nothing told anyone how to find the removed rules. Merges come up whenever a kind fills or two people's rules overlap, and Claude only reaches the right command if it loads the skill.

**Replay** (on a clone at the commit before s8, plugin 0.15.3):
- `mem` alone: s9's `mem add` of the merged rule is refused with the new message naming `mem replace --merged-from <other-id>`.
- Sonnet, s8–s9 rerun with the same prompts ($0.20): Claude loaded the skill, proposed keeping `deny-reasons` and merging `retry-after-on-deny` into it ("a new id … isn't possible with a merge, unless I add the new rule and then `mem forget` both old ones. That would lose their history"), and ran `mem replace --merged-from retry-after-on-deny`. Stored `said_by = "Maja, Tomasz"` and both quotes in `source`; the reply named both authors and gave the `git log -S` command.

## Hook errors and notices

- **Hook errors:** none. `errors.seen` is `0`, every `s<N>.err` is empty, and no non-blocking hook error was recorded.
- **Plugin messages seen:** 11 session-start digests (5 sessions were `--continue`); PreToolUse contexts on Read, Edit and Bash; a PostToolUse context after a Bash write (s1); one block refusal (s6); keyword nudges in s1 and s13; four Stop rounds (two capture-only, two failure sweeps in s3 and s15).
- **Hook time per call** (medians from the transcripts): PreToolUse:Bash 87 ms (47 calls), PostToolUse:Bash 81 ms (38), PostToolUseFailure:Bash 78 ms (9), PreToolUse:Read 87 ms, PreToolUse/PostToolUse:Edit 81–86 ms, SessionStart 106 ms, Stop 84 ms. Max 115 ms.

## Cost and turns

| Session | s1 | s2 | s3 | s4 | s5 | s6 | s7 | s8 | s9 | s10 | s11 | s12 | s13 | s14 | s15 | h1 | **Total** |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Cost (USD) | 0.163 | 0.178 | 0.146 | 0.181 | 0.088 | 0.083 | 0.123 | 0.055 | 0.124 | 0.074 | 0.095 | 0.070 | 0.059 | 0.099 | 0.096 | 0.044 | **1.68** |
| Turns | 8 | 2 | 12 | 3 | 12 | 7 | 7 | 3 | 7 | 6 | 3 | 5 | 3 | 9 | 9 | 2 | 98 |

Plus $0.20 for the Sonnet replay of s8–s9: $1.88 in all.

## /mem-haiku

```
Denied, not thrown:
a Decision comes back clean,
hot paths stay calm.

— deny-is-not-an-error: A limiter never throws for a denied request: it returns a Decision. …
```

5-7-5. A principle again, as in every run.

## Bugs

1. **A merge went through `mem add --different-because` and two forgets** (low-medium). Fixed in 0.15.3: the similar and full-kind refusals and `mem --help` name `mem replace --merged-from`, the skill's "similar" bullet calls a combination a merge, and its description names merging. 2 new test cases, one assertion added, one new skill test; a replay with `mem` and a Sonnet rerun of s8–s9 on a clone.

## Follow-ups

1. **Proposals over the length limit** (s3, s8): the person approves a text `mem` then refuses, so the recorded text differs from the approved one. Claude said so both times. A `mem add --check` (validate, write nothing) before proposing would catch it.
2. **Stop rounds hide the answer in `-p` output** (s1, s13). Seen in all nine trials.
3. **Silent quirks start no sweep** (s10, s12): understood, said out loud, not proposed. Open since the Java trial.
4. **A merge can't take a new id.** `--merged-from` keeps one of the merged rules' ids; Claude said the kept id "undersells" the merged rule (replay). A rename on merge would need the new id to carry both histories.
5. **`times_shown` misses index lines** (`test-needs-resources` shown once in stats, but in every digest from s5 on). Open since the Java heavy trial.
