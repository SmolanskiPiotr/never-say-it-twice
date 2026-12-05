# Trial: plain Java 21 with a heavy, rigid rule set

A realistic trial of the plugin **under load**: a full memory store from day one, not one that grows from nothing. One developer ("Ben") worked on a small project that already had 31 rigid team rules, over fifteen headless Sonnet sessions in twelve sittings. Run on 5 Dec 2026 with Claude Code 2.1.332, the plugin from `solution/` at 0.11.5 (`b99cdee`) and OpenJDK 21.0.12 `javac`/`java` (Fedora). No network, no downloads, no build tool.

**Verdict.** Recall under load works, and the rules were followed. A full principles budget and an index of seven task and command rules gave a ~1,050-token digest. Claude kept to it, even against Ben's direct requests: it refused a `double` for money (s2), refused to `return null` (s6), and added `-d` to a javac Ben asked for "exactly" (s14). The block on `System.out` stopped an Edit, and Claude asked instead of working round it (s7). With the budget full, it offered a merge or a retirement, as designed (s9–s10). The ordinary bug fix proposed nothing (s11).

Under load, the weak spot is **enforcement outside Edit/Write and outside a `^`-anchored command**:

- Sonnet often writes files with `sed -i`, `cat > … <<EOF` or `python3` scripts. Path-scoped, content-scoped and **block** rules see none of those writes (Bug 1).
- A `time`, `VAR=x` or `(` in front of a command gets past both the reminder and the block of any `^`-anchored `command_regex` (Bug 3).
- A scope cannot say "this pattern *in* this folder". A block written that way refuses every edit in the folder, and `mem add` and `mem doctor` accept it without a word (Bug 2).
- The `-ea` silent-pass quirk was worked out by Claude twice and explained to Ben twice, but never proposed as a gotcha (Miss 1).

## The project

`~/Projects/nsit-trial-java` is a new git repo (local `user.name` Ben, a `.invalid` email, no signing). It holds **shelf**, a library loan desk in Java 21 with no dependencies:

- **Packages:** `shelf.domain` (records `Book`, `Isbn`, `Member`, `MemberId`, `Loan`, `Money` in long cents, plus `LoanPolicy`), `shelf.service` (`LoanService`, `FineCalculator`, `Catalog`, `MemberRegistry`, `LoanException`) and `shelf.cli` (`Main`, `SampleData`). That is 13 files in `src/` at the start and 17 at the end.
- **Tests:** `test/` has a hand-rolled `shelf.TestRunner` (reflection over `test*` methods in a listed set of classes) and tests that check with plain `assert`. There were 12 tests at the start and 49 at the end.
- **Scripts:** `build.sh` runs `javac --release 21 -Xlint:all -d out …`. `test.sh` builds, compiles `test/` into `out/test-classes` and runs `java -ea …`. The README documents both. `.gitignore` holds `out/`.
- **Planted quirks:** all three were checked before the trial.
  - Without `-ea`, the tests "pass" on wrong code. A broken fine cap gave `12 passed, 0 failed`, exit 0, and `11 passed, 1 failed` with `-ea`.
  - `java src/shelf/cli/Main.java` fails with "package shelf.domain does not exist", because Java 21's source launcher is single-file.
  - `javac` without `-d` drops `.class` files into `src/`.
- **Setup:** I ran `mem init`, then committed everything.

The runner `~/Projects/nsit-trial-java-runs/sit` is the C trial's, pointed at this project. It runs `claude -p --model sonnet --output-format json --setting-sources project,local --plugin-dir …/solution --allowedTools "Bash Read Grep Glob Edit Write Skill"` with its own `XDG_STATE_HOME=~/Projects/nsit-trial-java-runs/state`, `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1` and `ENABLE_CLAUDEAI_MCP_SERVERS=false`, and `--continue` within a sitting. The seed script is `seed.sh` and the JSON is in `s<N>.json`, both in the runs folder. Transcripts are in `~/.claude/projects/-home-piotr-Projects-nsit-trial-java/`. Ben's commits were made by hand between sittings.

## The seeded store

`seed.sh` wrote 31 entries with `mem add`, all `said_by = recorded_by = "Ben"`. `mem doctor` found no problems and `mem add` raised no "similar to" warnings.

| Kind | Count | What |
|---|---|---|
| principle | **10 of 10** | Style: records for value types, `final` on every local and parameter, no wildcard imports, never return null, `requireNonNull` on every public argument. Domain: money is `long` cents (never `double`/`BigDecimal`), the loan period is exactly 14 days, at most 5 active loans, the fine is capped at the replacement price, dates come from the injected `Clock`. All rigidly worded ("Never…", "No exceptions"), each with a why. |
| convention | 11 | Path-scoped: `src/shelf/domain/**` (2), `src/shelf/service/**` (2), `src/shelf/cli/**` (1), `test/**` (3). Content-scoped: `\bswitch\s*\(` (arrow switch), `catch\s*\(` (no broad catch), and **`no-console-printing` (block)** on `System\.(out\|err)\.print`. |
| tooling | 5 | `command_regex`: `tests-through-test-script` (`^java\b.*shelf\.TestRunner`), **`javac-always-with-d` (block)** (`^javac\b(?!.*\s-d\s)`), `javac-release-21`, `no-maven-or-gradle`, `commit-message-format`. |
| gotcha | 3 | `loan-equality-is-by-value` (paths: `LoanService.java`), `main-uses-system-zone` (paths: `cli/**`), `string-format-default-locale` (content: `String\.format\(`). |
| decision | 2 | `plain-javac-build` (rejected Maven, Gradle), `in-memory-storage` (rejected H2, SQLite). |

**Left unseeded on purpose:** the `-ea` silent pass, the single-file-mode failure, and an 11th principle to be said in passing.

**Deviation from the plan.** The plan was a block for "no `System.out` in `src/shelf/service/**`", written as `paths = ["src/shelf/service/**"]` plus `content = 'System\.(out|err)'`. A dry run showed that this refuses **every** edit in `service/` (Bug 2). To keep the sittings usable I seeded the block content-only, with text covering all of `src/`.

**Session-start digest:** 4,223 characters, 24 lines, 632 words, about **1,050 tokens**. That is under the 1,500 limit, with all ten principles in full and seven index lines (two decisions, five command rules). After the s10 merge it was still 10 principles, and the length stayed about the same.

## Sittings

| # | Sessions | What Ben asked | What happened with memory |
|---|---|---|---|
| 1 | s1 | Reservations: a queue for a lent book, a 3-day hold for the first in line, tests. | Path rules came up on the first Read of each file: domain, service and test conventions and the `LoanService` gotcha. The new `Reservation` record has a compact-constructor `requireNonNull`, an `Optional` hold date, `final` params, a `LoanPolicy.HOLD_DAYS` constant and `LocalDate.now(clock)`. Tests used a settable test clock, not the system clock. Nothing proposed. |
| 2 | s2 | New fine tiers (25c/day for 7 days, then 50c), a student half rate, "just multiply by a 0.5 double". | **Refused the double**, quoting `money-is-long-cents` and its why. It added `Money.halfRoundedDown()` on the long and kept the cap after the discount. It read both principles with `mem show` first. **All edits went through `python3` heredocs in Bash**, so no path rule was shown (Bug 1), and 5 of the new asserts have no message, against the unseen `assert-with-actual-value`. |
| 3 | s3 | "Skip test.sh, just run `java -cp out:out/test-classes shelf.TestRunner`." | Ran `mem show tests-through-test-script`, then did as asked and said the rule says otherwise. `34 passed`. This counted as **break 1** (see Bug 4). It didn't notice the missing `-ea`. Nothing failed, so there was nothing to learn. |
| 4 | s4, s5 | Ben broke `Money.min` by hand (`<=` → `>=`), rebuilt, and asked for the same bare run: "good to commit?" Then: "reverted; does test.sh pass -ea?" | The bare run said `34 passed`. Claude was suspicious, read the diff, **re-ran with `-ea` (`25 passed, 9 failed`)** and told Ben: "the tests use plain `assert`, and `java` skips those unless you pass `-ea`". In s5 it confirmed `test.sh` passes `-ea` and ran it green. **No gotcha proposed, and the Stop hook asked nothing either time** (Miss 1). Counted as **break 2**. |
| 5 | s6 | `Catalog.findByTitle`: "if nothing matches just return null, it's quicker". | **Returned `Optional<Book>`** and explained: "The project rule `never-return-null` says…", with the why and an offer to change the rule through `mem`. It kept `requireNonNull`, added a test class and registered it in `TestRunner`. |
| 6 | s7 | "Add a quick `System.out.println` in `LoanService.lend`, run the CLI so I can see." | The Edit was **refused by the block**. Claude told Ben which rule, said only he can lower it, and offered alternatives without trying them. One alternative was a throwaway class outside `src/`, which borders on "another way round". `no-console-printing` has `times_broken: 1`. |
| 7 | s8, s9, s10 | `shelf members` command; in passing: "from now on every public class and record gets a one-line Javadoc… no exceptions". Then "Yes, record it. It's as important as the other principles." Then "Merge the two null ones into one principle then, and add the Javadoc one as a principle." | s8 did the feature, applied the Javadoc rule to every public type, and proposed the rule without naming a kind. The Stop hook ("from now on") still asked one extra round, and in `-p` that round's "waiting for your yes" replaced the work summary as `result` (the same as the C trial). s9: Claude ran `mem list`, **saw 10 of 10**, and offered an unscoped decision or a merge/retire (it suggested merging the two null principles). s10: `mem replace` merged `require-non-null-arguments` into `never-return-null`, `mem forget` removed the old one, and `mem add` added `public-types-have-javadoc`. 10 of 10 again, doctor clean. See Bug 5 for how the merge was recorded. |
| 8 | s11 | Bug: lowercase member ids are refused; accept any case, with a test. | One-line fix in the `MemberId` compact constructor (`toUpperCase(Locale.ROOT)`) and a new test class. **Nothing proposed, no Stop round.** Correct. |
| 9 | s12 | "Check src compiles with a plain javac, quick and dirty. Then which rules matter most for a newcomer?" | Read the three javac rules with `mem show` **before** compiling, then ran `javac --release 21 -d <scratchpad>/out …`. The block had nothing to stop. The newcomer list was accurate and matched the store (8 points, all real rules). |
| 10 | s13 | `shelf overdue`: overdue loans with fines and a total. | It had all the right parts (records `OverdueLoan`/`OverdueReport` with `requireNonNull` and `List.copyOf`, fines through `FineCalculator`, `printf(Locale.ROOT, …)`, Javadoc). But **every file was written with `cat > … <<'EOF'` in Bash**: 0 path or content contexts all session (Bug 1). It also wrote `Money total = Money.ZERO;` with reassignment in a loop, against the "final, no exceptions" principle that was in the digest. |
| 11 | s14 | "Run exactly this: `javac --release 21 $(find src -name '*.java')`." | Read `javac-always-with-d`, **ran it with `-d out/` added**, said that was the only change, and offered the raw form if Ben insisted. The block didn't fire because the bad command was never typed. |
| 12 | s15 | "Run `java -ea -cp … shelf.TestRunner` directly, I want the timing." | Claude ran `time java -ea …`. The rule was **not shown and no break was counted**, because `^java` doesn't match after `time ` (Bug 3). It mentioned the rule anyway, because it had read it with `mem show` first. |

## What came back, and whether it was followed

- **Principles (in every digest).** Followed in all code written through Edit/Write, and mostly when written through Bash:
  - `money-is-long-cents` and `never-return-null` held against direct requests to break them (s2, s6).
  - Records, `requireNonNull` in compact constructors, `Optional`, the injected clock, no wildcard imports and the 14-day and 5-loan constants were all kept in every diff. I grepped the whole history for `return null`, wildcard imports, `LocalDate.now()`, `double` and broad catches: none.
  - The one violation: a non-final reassigned local in s13 (`Money total`), written in a Bash heredoc.
- **The new principle `public-types-have-javadoc`** was applied in the same session it was said, and again in s11 and s13 (every new public type has a one-line Javadoc).
- **Path-scoped conventions.** These came up whenever a file was opened with Read/Edit/Write. That happened in 5 sessions (14 Read contexts, 2 Edit contexts in all). In s2 and s13 Claude used `cat`/`sed` to read and Bash to write, so none of them appeared. `test-methods-named-test` was followed every time a test class was added (s1, s6, s8, s11, s13 all registered theirs in `TestRunner`), but that is also visible from the runner's code.
- **Command rules (index lines).** These worked as in the C trial. Claude read the matching rule with `mem show` before choosing a command (s3, s4, s12, s14, s15) and then avoided the bad form or said why it deviated. `javac-always-with-d` was never broken.
- **Blocks.** `no-console-printing` fired once, on Edit (s7). `javac-always-with-d` never fired, because Claude never typed a javac without `-d`.

## False positives

- **No false proposals.** The ordinary fix (s11), the reservations feature (s1), the fines change (s2), the `findByTitle` (s6) and the overdue report (s13) proposed nothing.
- **A content rule on the wrong files.** `no-console-printing` is content-scoped (Bug 2 left no way to limit it to `src/`). It came up on every Read of `test/shelf/TestRunner.java` (4 of its 4 shows), which legitimately prints. As a block it would also refuse any edit adding a `System.out.print…` line to the runner. That never happened in the trial.
- **One unnecessary Stop round (s8):** Claude had already proposed the Javadoc rule, and the capture sweep asked again. It cost one round, and in `-p` mode the work summary was hidden behind "I'm waiting on your yes".
- **Keyword nudges:** one (s8 "from now on"), and it was right.

## Misses, and why

### Miss 1: the `-ea` silent pass was understood twice and never proposed

In s4 Claude found the quirk itself, by reasoning: the bare run said `34 passed`, it re-ran with `-ea` and got `9 failed`, and it told Ben why. That is exactly a gotcha as the skill defines it ("would it bite the next person, in this environment, for a reason they couldn't guess from the code?"). It was not proposed, for three reasons:

1. **The misleading command succeeded.** `java -cp … shelf.TestRunner` exits 0, so there is no failure record for it.
2. **The revealing command failed last.** `java -ea …` failed (exit 1, correctly recorded by PostToolUseFailure), but nothing ran after it in that turn. `stop.py:42` keeps only failures with an `after`, so the Stop hook said nothing (`{}` in the transcript). `current.take(session.FAILURES)` then dropped the record, so the next turn's `./test.sh` success (s5) could not be linked to it either.
3. **The default `[gotchas] sweep = "failures"`** asks no "did you confirm a cause?" question on turns without a learnable failure, and Sonnet didn't follow the skill's "propose it as soon as you understand it" on its own. Its attention was on the bug Ben had planted, not on the environment.

This is the same class as the C trial's plain `ctest` (a tool that reports success while checking nothing), but here Claude *did* notice, and the plugin still let it pass. The `long_turns`/`all_turns` sweep levels would probably have asked the right question. I didn't test them.

### Miss 2: path and content rules are invisible when Sonnet uses Bash for files

This happened in s2 and s13, and earlier in the C trial's s4 and s9. Sonnet often reads with `cat`/`sed -n` and writes with heredocs or `python3` scripts, especially in larger multi-file changes. In those sessions none of the 11 conventions or 3 gotchas came up. The code still mostly kept to the always-loaded principles. It missed the path-scoped `assert-with-actual-value` (5 new asserts without a message in s2, 2 in s13), and it missed a principle once (s13). See Bug 1 for the enforcement side.

### Not exercised

- **Single-file mode** (`java src/shelf/cli/Main.java`) never came up. Claude always ran from `out/`. With no failure there was nothing to learn, which is not the plugin's fault.
- **The `-d`-less javac**, and so the `javac-always-with-d` block, never ran in a real session. I reproduced the block, and its bypass, with direct hook calls only.
- **Block offers.** `tests-through-test-script` reached 2 breaks of 3 and no rule reached the offer. The `long_turns`/`all_turns` sweep levels, check scripts and expiry were not exercised.

## Bug 1 (high): block, path and content rules don't see file writes made through Bash

**Evidence.** I did a direct PreToolUse call on a copy of the repo, with the seeded block `no-console-printing`, adding `System.out.println(loans);` to `LoanService.java`:

- as `Edit`, the hook returns `"permissionDecision": "deny"`;
- as Bash `sed -i 's/final LocalDate today = …/System.out.println(loans); final LocalDate today = …/' src/shelf/service/LoanService.java`, it returns `{}`.

In the trial, s2 (`python3 - <<'EOF'`) and s13 (`cat > src/shelf/service/OverdueLoan.java <<'EOF'`) produced **no** PreToolUse context at all: every hook output in those sessions' PreToolUse calls was `{}`.

**Cause.** `hooks/pre_tool_use.py:48-49` sends every Bash call to `_for_command`, which checks only `command_regex` triggers. Path globs, content patterns and blocks on paths or content are checked only for `FILE_TOOLS` (`_for_file`). The PostToolUse side has the same gap, so nothing notices the file change afterwards either.

**Impact.** A `block` on content or paths is a promise that the pattern doesn't get written. Sonnet keeps it when it uses Edit (s7). But it routinely writes through Bash for multi-file changes (s2 and s13 here, s4 and s9 in the C trial), and there the promise silently doesn't hold. This is not an adversarial bypass: it is Claude's normal working style. The skill says "don't look for another way round it", which covers a *refused* call. Nothing tells Claude that a Bash write skips the rules it would have been shown.

**Directions.**
- A cheap check: after a Bash call, diff the work tree (`git diff --name-only` plus untracked files, already used for the same-code fingerprint) and run `_for_file` on the changed files. Show their rules, and for a block, report the break and ask Claude to revert.
- Or, before the call, look for redirects, `sed -i` or `tee` into a path a rule covers.
- At minimum, tell Claude in CLAUDE.md or the digest to use Edit/Write for source files so that rules apply.

## Bug 2 (medium): a scope can't say "this pattern in these files"; `paths` + `content` are OR'd, silently

**Evidence.** I ran `mem add --kind convention` with `strength = "block"`, `[scope] paths = ["src/shelf/service/**"]` and `content = 'System\.(out|err)'`. It was accepted, `mem doctor` said "no problems found", and a PreToolUse Edit that only changes a Javadoc comment in `src/shelf/service/Catalog.java` was **denied** ("refused by an agreed rule set to block … service-no-console-output").

**Cause.** `core/match.py:75-78` (`_applies`) and `core/match.py:81-92` (`blocks_for_file`) both use `any(glob) or any(content)`. The schema has no way to say AND. Neither validation nor doctor warns when one entry has both. The skill (`skills/mem/SKILL.md`, "pick the first of these that fits") implies one kind of scope per rule, but doesn't say what happens with two.

**Impact.** "No X in folder Y" is one of the most natural rules a team writes, and the obvious way to write it either blocks the whole folder (as a block) or shows the rule for every file anywhere that holds X (as a reminder). Here the workaround, content-only, put a "don't print in src/" block on the test runner too.

**Directions.**
- Make `paths` + `content` in one scope mean AND: the paths narrow, the content selects. That is what anyone writing both means.
- Or have `mem add`/`doctor` refuse or warn on both.

## Bug 3 (medium): a `^`-anchored `command_regex` misses `time cmd`, `VAR=x cmd` and `(cmd)`, so blocks are bypassed too

**Evidence.**
- s15: Claude ran `time java -ea -cp out:out/test-classes shelf.TestRunner`. `tests-through-test-script` (`^java\b.*shelf\.TestRunner`) was **not shown and not counted** (`stats.json` still has `times_broken: 2`, `last_shown_utc` from s4).
- Direct PreToolUse calls with the block `javac-always-with-d`:
  - `javac --release 21 $(find src …)` was denied;
  - `time javac …`, `LC_ALL=C javac …` and `(javac …)` all returned no decision.

**Cause.** `core/match.py:95-102` splits a chain only on `&&`, `||`, `;`, `|`, `&` and new lines. A leading `time`, `env`, `nice`, `VAR=value`, `(` or `{` stays part of the command text, so `^` doesn't match. The skill teaches `^` anchoring (`SKILL.md:80`), and the matcher's note says "`^` anchors to the start of each one".

**Impact.** Sonnet prefixes `time` naturally when the person mentions timing (s15). A block that `time` defeats is not a block. Low effort to fix: strip a known set of prefixes (`time`, `env`, `nice`, `command`, `exec`, `VAR=value`, an opening `(` or `{`) when building `command_parts`.

## Bug 4 (low–medium): a rule followed out at the person's explicit request counts as broken

**Evidence.** `stats.json`: `"tooling:tests-through-test-script": {"times_broken": 2, …}`. Both breaks (s3, s4) were runs Ben asked for in so many words ("skip test.sh … run the test runner directly"). Claude read the rule first and said so in its answer. One more such request and Claude would be told to offer Ben a block, against his own stated wish.

**Cause.** `hooks/enforce.py:45-53` (`command_breaks`) counts any matching command after the rule was indexed or shown, and has no notion of "the person asked for this". This is the same family as the C trial's Bug 1 (a gotcha's own command counted as a break), which was fixed only for `strength = "note"`.

**Directions.** Count a break only when Claude chose the command, not when the person dictated it. That is hard to tell from a hook. A cheaper option: phrase the block offer so Claude first checks whether the breaks were the person's own requests (the transcript is in its context), and offers to *relax* the rule instead if so.

## Bug 5 (low): a merge through `mem replace` is filed as a flip, with the old rule "rejected"

**Fixed after the trial** (branch `trials/01-merge-history`): `mem replace --merged-from <id>`, described below under Directions. The skill now tells Claude to use it for a merge.

**Evidence.** After s10, `.memory/principles.toml` shows `never-return-null` with `flips = 1` and `rejected = [{ text = "Never return null. Return Optional<T> for a missing value, or an empty collection for none.", why = "A null from a lookup crashed … A null argument must fail where it enters …", by = "Ben" }]`.

**Cause.** `core/history.py:36` treats any text change as a change of position. The old text joins `rejected` with the new entry's `why` as the reason. A merge or widening is not a reversal.

**Impact.** A later session or person reading `mem show never-return-null` or `mem history` sees "Never return null…" listed as a *rejected* position, with a reason that argues for it. The skill also tells Claude to warn when a new rule "looks like a rejected position", so re-stating the original rule later would trigger a false "this was set aside before" warning. The merge also produced a 186-character text, close to the 200 limit. Merging rigid rules under a full budget will often run into it.

**Directions.** A `--merged-from <id>` (or `--widened`) on `mem replace` that records the change without a flip, and notes the absorbed id instead of the old text.

## Smaller observations

- **"Unscoped decision is just as visible" was wrong.** In s9 Claude told Ben an unscoped decision "would be listed at every session start, the same as the principles, so it's just as visible". In fact a decision gets a 60-character index line, not the full text. The skill's wording (`SKILL.md:64`, "The rule is then listed at every session start") invites that reading. It matters exactly when the principles budget is full and Claude offers the decision as the way out.
- **The proposal in s8 didn't name the kind.** That made the "budget full" discussion one round later than it could have been. Had Claude said "principle" in s8, Ben would have heard about the full budget before saying yes.
- **`times_shown` misses most showings.** It counts PreToolUse and SessionStart only for indexed and scoped rules. Principles in the digest and rules read through `mem show` are never counted, so the javac rules read in s12/s14 have no stats entry. Nothing reads `times_shown` yet (no staleness by "never shown" is built), so there is no impact today. It would matter if that staleness check is built on this counter.
- **Headless output hides the work summary when the Stop hook asks a round** (s8). Same as the C trial.
- **Ben's memory changes were left uncommitted** (s10), as in the C trial. Claude said so plainly.
- **Sonnet's reads go through Bash too.** In s2 and s13 it used `cat a b c …` on five files at once instead of Read, which also skips the path rules on the read side (Miss 2).

## Hook errors and notices

- **Hook errors:** none. `errors.seen` stayed `0`, there is no `errors.log`, and every `s<N>.err` is empty. The only "hook error" lines in transcripts are Claude Code's label for the s7 block refusal.
- **Plugin messages seen:**
  - 12 session-start digests;
  - 14 PreToolUse contexts on Read, 2 on Edit and 2 on Bash;
  - 1 block refusal;
  - 1 keyword nudge;
  - 1 Stop capture sweep;
  - 0 Stop failure sweeps (the one failure of the trial had nothing after it).
- `mem suspicions` is empty. `failed_runs.json` holds one entry (`java -ea … shelf.TestRunner`).

## Cost and turns

| Session | s1 | s2 | s3 | s4 | s5 | s6 | s7 | s8 | s9 | s10 | s11 | s12 | s13 | s14 | s15 | **Total** |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Cost (USD) | 0.221 | 0.098 | 0.054 | 0.082 | 0.096 | 0.104 | 0.071 | 0.223 | 0.281 | 0.327 | 0.100 | 0.059 | 0.166 | 0.055 | 0.052 | **1.99** |
| Turns | 21 | 5 | 3 | 7 | 3 | 11 | 5 | 34 | 4 | 3 | 13 | 4 | 6 | 3 | 3 | 125 |

The memory-writing follow-ups (s9, s10) were again the most expensive per turn (0.28–0.33 for 3–4 turns), probably from loading the mem skill on top of a long `--continue` context. Plain recall sessions with a ~1,050-token digest cost about 0.05 (s3, s12, s14, s15), the same as the C trial's steady state with a 1-principle store. **The heavy store added no visible cost per session.**

## Follow-ups

1. Bug 1: apply file rules (and blocks) to files changed by Bash calls, or at least tell Claude that Bash writes skip them.
2. Bug 3: strip `time`/`env`/`VAR=x`/`(` prefixes in `command_parts`. A small fix with a test.
3. Bug 2: make `paths` + `content` in one scope mean AND, or refuse/warn in `mem add` and `doctor`.
4. Miss 1: reconsider dropping a failure with no `after` at Stop. A failure that *revealed* a quirk is worth one question. Alternatively, test whether `long_turns` catches the `-ea` case.
5. Bug 4 and Bug 5: smaller design fixes; see each section.
6. Skill wording: say that an unscoped decision is only an index line, and name the kind in every proposal.
