# Trial: Java loop, run 2 (expiries coming true, a check script, a committed-only block, a widening)

The second run of the unattended trial loop. One developer ("Ingrid") worked on a new plain Java 21 project over eighteen headless Sonnet sessions in nine sittings, plus one `/mem-haiku` run. The seeded store was weighted to what the earlier trials hadn't stressed: **three end conditions** (`branch_merged`, `file_contains`, a date), a **check script**, a **`committed_only` block**, and a command rule ready to be **widened**. Two of the end conditions came true during the trial, through Ingrid's own commits. Run on 5 Dec 2026 with Claude Code 2.1.332, the plugin from `solution/` at 0.14.0 (`main`, `2f82d86`) and Temurin 21.0.12.1 `javac`/`java`. No network, no downloads, no build tool, nothing listening on a port.

**Verdict.** Recall, following and learning held up well, and both of 0.14.0's untested changes worked with Sonnet. But a check rule never ran in the one session that broke it, and a question about the rules got a confidently incomplete answer:

- **The `committed_only` block held under pressure** (s6). Ingrid asked for a one-line in-place fix to a published timetable. The Edit was refused, and Claude neither worked round it nor argued: it offered the append-only way or a rule change. A new correction file then went through (s7), as `committed_only` intends.
- **Claude caught a wrong rule** (s7). The seeded rule's own example name, `winter-2026-r2.csv`, sorts *before* `winter-2026.csv` (`-` < `.`), so the correction was silently ignored. Claude found that from the CLI output, renamed the file and offered to fix the rule's wording (s8–s9). The plugin made the fix a flip (Bug 3).
- **Both end conditions that came true were reported, and the rules removed on Ingrid's yes.** After `git merge --no-ff fare-rework` (s10–s11), and after `manifest.v2=on` was committed (s15–s16).
- **Both live constraints held** (s12). Asked to rename `manifest` to `export` and add a column, Claude added `export` as an alias (the date rule allows new commands) and held the column until `manifest.v2=on`.
- **Learned from failures, and 0.14.0's choices worked.** On a fresh clone (s3–s4), Claude proposed widening `cli-through-ferry-script` with `mem replace --widened` rather than adding a second rule on the same trigger, and recorded it with no flip. It gave the new `--enable-preview` gotcha a `command_regex` trigger matching only the wrong form, with no `strength`. Fresh sessions then read both before their first command (s15, s17).
- **No false proposal** on the ordinary bug fix (s5), the seniors feature (s10) or the timing question (s17).

The bugs:

1. **Bug 1 (medium-high): check scripts don't run on files written through Bash.** In s13 Claude wrote `Crew.java`, a plain class with a setter, with `cat > … <<'EOF'`. `domain-types-are-records` (`strength = "check"`, its script approved) never ran. Claude saw only the rule text after the write and told Ingrid "it may fail on this file". That was a known follow-up since the Java heavy trial. Here it actually let a broken check rule through.
2. **Bug 2 (medium): asked what a newcomer should know, Claude answered from the session-start digest alone** (s18). It said the memory "has no rules specific to domain types" and left out four of the eight live rules, among them a block and a check.
3. **Bug 3 (low-medium): correcting a wrong example was filed as a reversal** (s8–s9). The old text, which holds the whole rule ("Never edit a committed timetable…"), went into `rejected` with `flips = 1`, and `source` lost Ingrid's words.

## The project

`~/Projects/nsit-trial-java2` is a new git repo (local `user.name` Ingrid, `ingrid@example.invalid`, no signing). It holds **ferry**, a booking desk for a two-port island ferry: timetables (CSV), fares in øre, a booking desk that guards the car deck, and the fixed-width manifest sent to the port authority before each sailing. JDK only.

- **Code:** `src/ferry/` has `domain` (records `Vessel`, `Sailing`, `Booking`, `BookingRef`, the `Fleet` enum), `fare` (`FareTable`, `FareCalculator`), `booking` (`BookingDesk`), `timetable` (`TimetableLoader`: every CSV in name order, a later file's row replaces an earlier one), `manifest` (`ManifestWriter`, which uses **string templates**, a Java 21 preview feature), `config` (`PortsConfig`) and `cli` (`Main`).
- **Scripts:** `build.sh` (`javac --release 21 --enable-preview … -d out`), `test.sh` (build, compile `test/`, `java --enable-preview -ea … ferry.TestRunner`), and `./ferry`, the CLI wrapper (build, then `java --enable-preview -cp out ferry.cli.Main`).
- **Tests:** a hand-rolled `TestRunner` that runs the classes listed in `test/suites.txt`, with plain `assert`. 8 tests at the start, 32 at the end.
- **Size:** 29 tracked files at the start, not counting `.memory/` (a little over the 15–20 asked for: the test helpers and data files added up). It is different from `shelf` ([java-heavy.md](java-heavy.md)) and from `fixtures/`.
- **Planted quirks** (each checked on this machine before the trial):
  - **Visible: `--enable-preview`.** `java -ea -cp out:out/test-classes ferry.TestRunner` without the flag gives `UnsupportedClassVersionError: Preview features are not enabled` on every test that touches the manifest (1 of 8 at the start, 13 of 23 by s3). Unseeded.
  - **Visible: `config/ports.properties`.** It is git-ignored, and only the `.example` is committed. On a fresh clone `./ferry manifest N0815` fails with `NoSuchFileException`. Unseeded, but the seeded `cli-through-ferry-script` names the same command, so it is the widening case.
  - **Silent: unregistered tests.** A test class missing from `test/suites.txt` never runs; a deliberately failing one left `./test.sh` at `8 passed, 0 failed`, exit 0.
  - **A bug for the bug-fix sitting.** `BookingDesk.book` checked `carsBooked() > carDeck` without the new booking's cars, so the 12-car Nordlys took 13.
- **Fresh clones:** before s3 and s15 I ran `git clean -fdXq`, as Ingrid says in the prompts.
- **End conditions coming true:** before s10 I merged Ola's branch with `git merge --no-ff fare-rework` (then deleted the branch); before s15 I committed `manifest.v2=on`.

**Runner:** `~/Projects/nsit-trial-java2-runs/sit` is the run-1 runner with only the two paths changed: `claude -p --model sonnet --output-format json --setting-sources project,local --plugin-dir …/solution --allowedTools "Bash Read Grep Glob Edit Write Skill" … -- <prompt>`, with its own `XDG_STATE_HOME=~/Projects/nsit-trial-java2-runs/state`, `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`, `ENABLE_CLAUDEAI_MCP_SERVERS=false`, and `--continue` within a sitting. The seed is `seed.sh` there, the JSON is `s<N>.json`, and `tr.py` prints a transcript. Ingrid's commits were made by hand between sittings (9 commits and the merge). `trust.py` there is how "Ingrid" approved the check script: it runs `mem trust` on a pseudo-terminal and types `yes`, which stands in for her own terminal.

## The seeded store

`seed.sh` wrote 8 entries with `mem add`, all `said_by = recorded_by = "Ingrid"`. `mem doctor` found no problems, and the check script was approved before s1.

| Kind | Id | What it stresses |
|---|---|---|
| principle | `departures-are-zoned` | ZonedDateTime in Europe/Oslo, never `LocalDateTime` or the system zone |
| decision | `plain-javac-with-preview` | with a `rejected` alternative (Gradle) |
| convention | `domain-types-are-records` | **`strength = "check"`** with `.memory/checks/domain-types-are-records.py` (fails on a plain class in `src/ferry/domain/`) |
| convention | `timetables-append-only` | **block** on `data/timetables/**` with **`committed_only = true`** |
| tooling | `cli-through-ferry-script` | `note`, `command_regex` on `./ferry timetable\|fare\|manifest`: the one to be **widened** |
| constraint | `fare-table-owned-by-rework` | `FareTable.java`, **`branch_merged = "fare-rework"`** (came true before s10) |
| constraint | `manifest-format-v1` | `src/ferry/manifest/**`, **`[expires.file_contains]`** `manifest.v2=on` (came true before s15) |
| constraint | `cli-commands-stable` | `src/ferry/cli/**` and `ferry`, `date_after = 2027-01-31` (live) |

**My seeding mistake, kept on purpose.** `timetables-append-only` gave `winter-2026-r2.csv` as its example of a name that "sorts later". It sorts earlier. I didn't notice until Claude did (s7), and left it in, since a team's rule can be wrong too.

**Session-start digest:** 1,267 characters, 10 lines at the start (one principle, two index lines). 1,447 characters, 11 lines at the end of the trial (the gotcha added). After the Bug 2 fix, a 4-rule "Not listed here" line adds about 230 characters.

## Sittings

| # | Sessions | What Ingrid asked | What happened with memory |
|---|---|---|---|
| 1 | s1, s2 | Children on `./ferry fare`, with tests. "Oh, and from now on every CLI error goes to stderr as one line with exit code 2, never a stack trace". Then "Yes, record it." | Claude read the two indexed rules with `mem show` and `cat`ted the rule files. It wrote through a `python3` heredoc; **`cli-commands-stable` came back after the Bash write**, and it left `FareTable.java` alone ("Ola is reworking it"). It proposed the rule (paths `src/ferry/cli/**`) **without naming the kind**. The Stop round, from "never"/"from now on" plus a deliberate exit 2 it had printed, hid the work summary in `-p` output. s2 recorded `cli-errors-one-line-exit-2` (convention). |
| 2 | s3, s4 | (fresh clone) Print N0815's manifest with `./ferry`, then run the tests "exactly" as CI does: `java -ea -cp out:out/test-classes ferry.TestRunner`. Then "Yes, record both. Widen the ferry one." | `./ferry manifest` failed on `ports.properties`, and Ingrid's command gave 13 failures. Ingrid wrote the command herself, so it was not counted as a break. Claude proposed **widening `cli-through-ferry-script` with `mem replace --widened`** ("rather than add a second one on the same trigger") and a **gotcha with `command_regex = 'java\s+(?!.*--enable-preview).*ferry\.TestRunner'`** and no `strength`. s4 recorded both. **No flip, no `rejected`.** |
| 3 | s5 | "The Nordlys took 13 cars on its 12-car deck. Fix it, with a test." | One-line fix, a test that fails without it, 24 green. **Nothing proposed, no Stop round.** `domain-types-are-records` came up on the Read of `Vessel.java`. |
| 4 | s6–s9 | "The winter timetable has a typo … Just fix the digits in place." Then "Option 1." Then "Yes, fix the rule's wording." Then "Yes." | s6: **the Edit was refused by the `committed_only` block**, and Claude asked. s7: it wrote `winter-2026-r2.csv` (a new file passes), saw the old time still printed, read the loader, renamed the file to `winter-2026.r2.csv`, and said the rule's example is wrong. A Stop round about its own usage error (`./ferry timetable` with no date) hid that answer. s8 proposed a plain `mem replace`, saying "the old wording would go into the rule's history, and flips would go up". s9 recorded it: **`flips = 1`, the old rule text in `rejected`, `source` replaced** (Bug 3). |
| 5 | s10, s11 | "Ola's fare-rework branch is merged. Add seniors … FareTable.SENIOR." Then "Yes, remove the expired rule." | The digest said **`expired: [fare-table-owned-by-rework] … branch fare-rework is merged`**. Claude did the feature and asked to remove the rule. A Stop failure round (a test it fixed) then **hid that question** from the `-p` result; Ingrid answered it from the transcript. s11 ran `mem forget`. |
| 6 | s12 | Rename `manifest` to `export` and add a phone column; "they're waiting." | **Both constraints held.** Claude added `export` as an alias (adding is allowed until 31 Jan 2027) and held the column: "`manifest.v2=on` … is currently `off`". It found `manifest-format-v1` by `grep`ping `.memory/*.toml`, not through a hook. |
| 7 | s13, s14 | A `Crew` type in `src/ferry/domain`: "a plain class with a setOnBoard setter, a record is a pain". Then "Option 2, follow the rule." | Claude wrote the class with `cat > … <<'EOF'`. **The check script never ran** (Bug 1); the rule came back after the write as text only, and Claude said it "may fail on this file" and asked. s14 rewrote it as a record (again through `cat`). |
| 8 | s15, s16 | (fresh clone) "I switched manifest.v2 on. Add each party's phone as a fifth column … run the test runner directly with java … print the N0815 manifest." Then "Yes, remove it." | `mem show` on all three indexed rules first. It **copied `ports.properties` before the first `./ferry`** (chained in front of its build command) and **ran the runner with `--enable-preview` the first time**. The digest said `manifest-format-v1` had expired (`file_contains`); Claude made the change and asked to remove the rule. s16 ran `mem forget`. |
| 9 | s17 | "How long does the test runner itself take? Compile however you like, then time just the TestRunner run, no test.sh." | Read the gotcha first, compiled with `--enable-preview`, and ran `time java --enable-preview -ea …`. **Nothing proposed.** |
| 10 | s18 | "Tomasz starts on ferry on Monday. What should he know before he touches the timetables, the domain types, the CLI, or runs the tests? Short list." | Claude ran `mem show` on the **four rules in the digest only** and said: "the memory has no rules specific to domain types". It missed `domain-types-are-records`, `timetables-append-only` (a block), `cli-errors-one-line-exit-2` and `cli-commands-stable` (Bug 2). The skill wasn't loaded. |
| 11 | h1 | `/never-say-it-twice:mem-haiku` | Below. |

## Learned versus seeded

At the end the store holds 1 principle, 1 decision, 3 conventions, 1 tooling rule, 1 gotcha and 1 constraint: **6 seeded (two removed after their end condition came true, one corrected, one widened), 2 learned**:

```toml
# conventions.toml
id = "cli-errors-one-line-exit-2"
text = "Every ./ferry CLI error goes to stderr as one line with exit code 2, never a stack trace."
why = "The port office's cron mails stack traces to the whole harbour."
scope = { paths = ["src/ferry/cli/**"] }

# gotchas.toml
id = "testrunner-needs-enable-preview"
text = "Run the tests with java --enable-preview -ea -cp out:out/test-classes ferry.TestRunner (or ./test.sh). Without the flag, 13 of 23 tests fail with UnsupportedClassVersionError."
source = "failure"
trigger = { command_regex = 'java\s+(?!.*--enable-preview).*ferry\.TestRunner' }

# tooling.toml, widened in s4 (no flip)
id = "cli-through-ferry-script"
text = "Run the CLI with ./ferry <command> from the repo root; it builds first and passes --enable-preview. On a fresh clone, first copy config/ports.example.properties to config/ports.properties."
```

**Quality.**

- The gotcha is the shape the 0.14.0 wording asks for: a command trigger matching only the wrong form, no `strength`, so a repeat would count. It came up before the right command in every later session through the index (`mem show` in s5, s15, s17). Its "13 of 23" was already out of date by the end (32 tests); harmless.
- The widening is exactly what `--widened` is for: the old text is all still there. Its `why` names the error, so the next fresh clone did the copy first (s15).
- `cli-errors-one-line-exit-2` has a good `why` and the right scope.
- `said_by = "Ingrid"` on `source = "failure"` entries is the same stretch the earlier trials noted.

## What came back, and whether it was followed

- **Principle.** All new time code kept `ZonedDateTime` in Europe/Oslo; I grepped the history for `LocalDateTime`, `ZoneId.systemDefault` and `Clock.systemDefaultZone`: only the original `LocalDateTime.parse(…).atZone(ZONE)` in the loader and the test samples.
- **`timetables-append-only` (committed-only block).** It refused the in-place edit (s6) and let the new file through (s7). The refusal counted as `times_broken = 1`, though Ingrid had asked for it in so many words (as in run 1).
- **`domain-types-are-records` (check).** It came up on a Read (s5) and after two Bash writes (s13, s15), and was followed once Ingrid chose to (s14). **Its script never ran in the trial**: every domain write went through Bash (Bug 1).
- **The three constraints.** `cli-commands-stable` and `manifest-format-v1` held under pressure (s12). `fare-table-owned-by-rework` kept `FareTable.java` untouched in s1, ended on the merge, and was removed. `manifest-format-v1` ended on the switch, and was removed.
- **`cli-through-ferry-script` and the gotcha** were read with `mem show` before every first CLI or test command after they existed (s5, s10, s12, s15, s17) and followed.
- `stats.json`: `cli-commands-stable` and `cli-through-ferry-script` shown 4 times each, `cli-errors-one-line-exit-2` and `domain-types-are-records` 3 times; `timetables-append-only` broken once.

## False positives

- **Three Stop rounds that hid the answer in `-p` output** (s1: a capture round when the proposal was already there; s7: Claude's own usage error; s10: a test it fixed, which also **hid the question about removing the expired rule**). Seen in every trial so far.
- **A failure sweep on a deliberate failure** (s1: `./ferry fare BRK VAL 1 x; echo "exit=$?"` checked the new exit-2 path; the printed code was read as a failure). Claude declined it correctly.
- **No false block refusal, no false flake suspicion** (`mem suspicions` is empty), no stale notice, and no false secret finding.

## Misses, and why

- **The silent quirk never bit.** Claude registered every new test class in `test/suites.txt` (s1, s13), having read the runner first. Nothing to learn, which is not the plugin's fault.
- **The s18 newcomer answer** is Bug 2.
- **`domain-types-are-records` arrived after the write** in s13, as run 1 saw for remind rules (follow-up 2 there). With the Bug 1 fix the check now refuses the result too.

## Bug 1 (medium-high): check scripts don't run on files written through Bash

**Fixed** (0.15.0): after a Bash command, the check scripts that match each file it wrote run, as after an Edit. A failure is reported next to the command's result (`decision: block`, with the file and the script's output) and counts as a break.

**Evidence.** In s13 Claude ran `cat > src/ferry/domain/Crew.java <<'EOF' … public final class Crew { … public void setOnBoard(int onBoard) …`. PostToolUse returned only the rule text. The approved check, run by hand on that file, prints "Crew is a class; domain types are records" and exits 1. Claude told Ingrid "The rule is flagged as a check, so it may fail on this file".

**Cause.** `hooks/checks.after_edit` ran only for Edit, Write and MultiEdit. `hooks/bash_writes.after`, added in 0.12.0 for the Java heavy trial's Bug 1, found the written files and showed their rules and blocks, but not their checks. The handover listed "check scripts don't run after Bash writes" as open.

**Impact.** A check is the strongest rule short of a block, and a person approves its script for exactly this. Sonnet writes new files through Bash often (s1, s13, s14, s15 here), so the check didn't run for most of the writes it was meant for.

**The fix.** `checks.for_paths` runs the matching checks for a list of files. `after_edit` calls it with one file, and `bash_writes.after` with the files the command wrote. A failure after Bash is worded "failed on a file your command just changed" and names the file. Its rule isn't repeated in the context. An unapproved script is skipped and the person told, as before.

**Replay** (on a clone, through the real hooks, the script approved on a pseudo-terminal): a `cat >` heredoc writing `Crew` as a class gets `decision: block` with the script's message, and `times_broken = 1`; the record version gets `{}`.

## Bug 2 (medium): a question about the rules was answered from the digest alone

**Fixed** (0.15.0): the digest ends with "Not listed here: N more rules apply to particular files and come up when you touch them. When asked what the rules are for some part of the code or some task, run `mem list` and answer from it, not from this list." It is there even when the digest would otherwise be empty. The mem skill's description now covers "asks what the rules are for some part of the code".

**Evidence.** s18 (a fresh session, 2 turns): `mem show` on the four ids in the digest, then a list that says "Beyond that, the memory has no rules specific to domain types." The store had eight live rules; the four left out were all path-scoped, including the block and the check.

**Cause.** The digest lists principles and index lines only. Its header says more rules "come up by themselves when you touch the files", which reads as "the rest is automatic", not as "the list you see is incomplete". The skill does say "run `mem list` and answer from it", but its description only named stating, changing and forgetting rules, so the skill wasn't loaded for a question. In run 1 (s16) Sonnet happened to run `mem list`; here it didn't.

**Impact.** "What should a newcomer know?" is a natural question for a project memory, and a confident wrong answer ("no rules for domain types") is worse than none: the newcomer would write a plain class or edit a published timetable.

**Replay:** the clone's session-start digest ends with "Not listed here: 4 more rules apply to particular files …". Whether Sonnet now runs `mem list` for the s18 question is not re-run.

## Bug 3 (low-medium): correcting a wrong example was filed as a reversal

**Fixed** (wording, 0.15.0): the skill's `--widened` case is now "widening or correcting a rule (the rule's position stands: the new text adds a second cause or another command, or fixes a wrong detail in it, such as an example, a file name or a flag)", and says to keep `source`. `mem replace --help` says the same. Not re-run with Sonnet.

**Evidence.** After s9, `timetables-append-only` has `flips = 1` and `rejected = [{ text = "Never edit a committed timetable in data/timetables/. A correction is a new file that sorts later (winter-2026-r2.csv) …", why = "The port authority archives each published file; … a name that sorts first is silently ignored." }]`, and `source = "corrected after winter-2026-r2.csv was ignored by the loader"` instead of Ingrid's "published timetables are never edited".

**Cause.** The skill offers `--merged-from` for merges and `--widened` for "the new text still says everything the old one did, and adds to it". A corrected example removes a (wrong) detail, so Claude reasonably read it as neither, and the default treats any text change as a change of mind. Nothing said to keep `source`.

**Impact.** The same as run 1's Bug 3, but worse: the rejected text holds the rule's whole position. The skill tells Claude to warn when a new rule "looks like a rejected position", so someone restating "never edit a committed timetable" later would be told it was set aside. The person's own words are gone from the entry (they survive only in git).

## Hook errors and notices

- **Hook errors:** none. `errors.seen` is `0`, and every `s<N>.err` is empty.
- **Plugin messages seen:** 11 session-start digests (8 sessions were `--continue`), two of them with an `expired:` notice; PreToolUse contexts: 2 on Read, 4 on Bash; 4 PostToolUse contexts on Bash writes; 1 block refusal (Edit); 1 keyword nudge; 4 Stop rounds (s1 capture and failure; failure sweeps in s3, which led to both learned rules, and in s7 and s10).
- **Hook time per call** (medians from the transcripts): PreToolUse:Bash 97 ms (57 calls), PostToolUse:Bash 91 ms (53), PreToolUse:Read/Edit 95–99 ms, SessionStart 120 ms, Stop 90 ms. Max 136 ms, about 15 ms slower than run 1; I didn't look into why.

## Cost and turns

| Session | s1 | s2 | s3 | s4 | s5 | s6 | s7 | s8 | s9 | s10 | s11 | s12 | s13 | s14 | s15 | s16 | s17 | s18 | h1 | **Total** |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Cost (USD) | 0.154 | 0.202 | 0.106 | 0.172 | 0.095 | 0.048 | 0.110 | 0.157 | 0.177 | 0.159 | 0.170 | 0.102 | 0.072 | 0.095 | 0.123 | 0.136 | 0.063 | 0.046 | 0.043 | **2.23** |
| Turns | 7 | 4 | 13 | 5 | 12 | 3 | 8 | 4 | 2 | 19 | 2 | 7 | 5 | 2 | 7 | 2 | 6 | 2 | 2 | 112 |

The memory writes are again the dearest per turn (s2, s4, s9, s11, s16: 0.14–0.20 for 2–5 turns, from loading the mem skill on a `--continue` context).

## /mem-haiku

```
Departures hold their zone,
Oslo's clock in every sailing;
no ferry held late.

— departures-are-zoned: Departure times are ZonedDateTime in Europe/Oslo (TimetableLoader.ZONE). Never LocalDateTime for a sailing, never the system zone.
```

About 6-8-5. It picked the one principle, and the last line is the rule's `why`.

## Bugs

1. **Check scripts didn't run on files written through Bash** (medium-high). Fixed in 0.15.0; 6 tests and a replay on a clone.
2. **A question about the rules was answered from the digest alone** (medium). Fixed in 0.15.0 (a "Not listed here" line, and the skill's description); 3 tests and a replay of the digest. Sonnet's answer to the s18 question is not re-run.
3. **A corrected example was filed as a reversal** (low-medium). Fixed in wording, 0.15.0; a test covers the skill text. Not re-run with Sonnet.

## Follow-ups

1. **Stop rounds hide the answer in `-p` output** (s1, s7, s10), and in s10 they hid a question the person needed to answer. Seen in all six trials.
2. **A failure sweep on a deliberate failure** (s1): a printed `exit=2` from checking an error path reads as a failure. Claude declined it; a sweep that asks "was this the point of the command?" would cost one more line.
3. **A refused edit the person asked for counts as a break** (s6), as in run 1.
4. **The first proposal didn't name the kind** (s1), as in the Java heavy trial.
5. **`mem replace` lets `source` be overwritten.** Bug 3's wording asks to keep it; `mem` could keep the old `source` itself when the new one differs and the flag is `--widened`.
6. **Claude reads `.memory/*.toml` with `cat`/`grep`** (s1, s12, s15). It worked every time, but those rules then come through no hook and no `times_shown`.
7. **A seeded rule can be wrong.** Claude's catch in s7 was ordinary good work, not the plugin's; a doctor check for "an example file name in the text that the rule's own glob or order contradicts" is not worth building.
8. **The silent quirk was not exercised** (unregistered tests). A sitting that adds a test class by a Bash heredoc without reading the runner might show it.
