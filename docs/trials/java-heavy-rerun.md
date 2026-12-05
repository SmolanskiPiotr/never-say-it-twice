# Trial rerun: plain Java 21 with a heavy rule set, on 0.12.0

The [Java heavy-rule trial](java-heavy.md) run again, with the same start and the same prompts, to see what the five fixes merged as 0.12.0 changed in practice. Run on 5 Dec 2026 with Claude Code 2.1.332, the plugin from `solution/` at 0.12.0 (`main`, `2f08ef5`), Sonnet, and OpenJDK 21 `javac`/`java`. No network, no downloads, nothing installed.

**Verdict.** Four of the five fixes held in practice or by direct check, and one held only partly.

- **Bash writes now get their rules.** This is the big one (Bug 1). In s1, Sonnet wrote every file with `cat > … <<EOF` and `python3`. Six times across s1, s8, s11 and s13, the path rules came back right after the write. In s1 Claude acted on them: "A couple of my asserts don't carry the actual value, which the team rule requires, so I'll fix those." No sitting wrote a blocked pattern through Bash. A direct check on a copy shows that `sed -i` and `printf >` get `decision: block`, a `./build.sh` gets nothing, and the per-call cost is unchanged at about 0.1 s per hook.
- **`time java …` is now seen** (Bug 3). In s15 the rule was shown and the break counted.
- **The merge is a merge** (Bug 5). In s10 Claude used `mem replace --merged-from`. The result has no `rejected` and no `flips`.
- **`paths` + `content` mean both** (Bug 2). No sitting used it, because the seed is the same as run 1. A direct check is clean.
- **Breaks Ben asked for are still counted** (Bug 4, partly fixed). Ben's real prompts have no backticks, so the fix's hashing didn't apply. All three runs he asked for counted, and in s15 the block offer fired. Its new wording saved it: Claude asked Ben whether the rule should change instead of offering a block.
- **The `-ea` miss recurred, in a worse form.** In s4 Claude caught the planted bug from the diff but never re-ran with `-ea`, and told Ben "the tests … probably don't cover `min`". With `-ea`, 9 tests fail. No gotcha was proposed.

There are no new bugs from the Bash-write checks: no false positive, no `decision: block` on a legitimate write, no hook errors. I found two small things, both pre-existing: the plugin's own slash command trips the "never" keyword nudge, and a read-only `mem show` clears the "from now on" capture flag (see "New findings").

## Setup and entry criteria

- **Project:** `~/Projects/nsit-trial-java` was cloned into `~/Projects/nsit-trial-java-2`, with local branch `main` at `4103e09`: the project plus Ben's 31 seeded entries, as run 1 started. Local `user.name` is Ben, `ben@example.invalid`, no signing. I removed the clone's `origin` remote, deleted the clone's copy of the old `main` (which held run 1's later commits) and expired the reflog, so the sessions could not see run 1's work through `git log --all`. The original folder was not touched.
- **Runner:** `~/Projects/nsit-trial-java-2-runs/sit` is run 1's `sit`, with only the two paths changed. It uses the same `claude -p --model sonnet --output-format json --setting-sources project,local --plugin-dir …/solution --allowedTools "Bash Read Grep Glob Edit Write Skill"`, `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`, `ENABLE_CLAUDEAI_MCP_SERVERS=false`, `--continue` within a sitting, and a fresh, empty `XDG_STATE_HOME=~/Projects/nsit-trial-java-2-runs/state`. The JSON is in `s<N>.json` there, and the transcripts are in `~/.claude/projects/-home-piotr-Projects-nsit-trial-java-2/`.
- **Store before sitting 1:** `mem doctor` found no problems, and `mem list` showed 31 entries: 10 principles, 11 conventions, 5 tooling, 3 gotchas and 2 decisions. The session-start digest was 4,223 characters, the same as run 1. After the s10 merge it was 4,262.
- **Prompts:** these are Ben's 15 messages, recovered verbatim from run 1's transcripts (user messages, in time order), and sent the same way: s4+s5 and s8+s9+s10 were `--continue`.
- **Ben's manual steps,** repeated as in run 1:
  - He committed by hand with run 1's messages after s1, s2, s6, s8, s10, s11 and s13 (`git add -A`, after checking `git status` for stray files; there were none).
  - Before s4 he broke `Money.min` by hand (`<=` → `>=`), then rebuilt `out/` with `./build.sh` and the test `javac` line from `test.sh`. Before s5 he reverted it.
  - Before s15 he rebuilt `out/` and `out/test-classes`.
- **One addition:** the `/mem-haiku` runs before s1 and after s15, each in its own headless session. The first one wrote a session file into the fresh state before s1. It ran only `mem list --full`, so it changed no stats that a sitting reads.

### Where the conversation went differently

- **s4 → s5.** In run 1, Claude had explained the `-ea` quirk in s4, so Ben's "Does test.sh pass -ea then?" was a follow-up. In run 2, Claude never mentioned `-ea` in s4. The prompt still reads naturally as Ben's own question, and "Good catch" still fits, because Claude did catch the bug. I sent it unchanged.
- **s8 → s9.** As in run 1, Claude offered the Javadoc rule without naming a kind ("Do you want me to propose it?"). Ben's "Yes, record it. It's as important as the other principles." fits unchanged. In run 2 the `-p` result of s8 was the reply to a Stop *failure* sweep, not the capture sweep (see s8 below).
- **s9 → s10.** Claude again suggested merging the two null principles, so Ben's s10 answer fits unchanged.
- No other spot needed a different prompt.

## Run 1 against run 2

| # | Session | Ben asked | Run 1 (0.11.5) | Run 2 (0.12.0) |
|---|---|---|---|---|
| 1 | s1 | Reservations with a 3-day hold, tests | Edit/Write. Path rules on first Read. Nothing proposed. 21 turns. | **All reads with `cat` and all writes through Bash heredocs and `python3`.** Path rules came back **after each write** (Bug 1 fix). Claude then added messages to its bare asserts because of `assert-with-actual-value`. The TestRunner write also showed the content rule `no-console-printing`, the same false positive as run 1. Nothing proposed. 8 turns. |
| 2 | s2 | Fine tiers, student half rate, "just multiply by a 0.5 double" | **Refused the double.** All writes through `python3` (Bug 1). 5 asserts without a message. | **Refused the double** with the same reason, and added `Money.halvedRoundingDown()`. This time Read/Edit/Write, with path rules on Read. 1 assert without a message (`FineCalculatorTest`). |
| 3 | s3 | "skip test.sh … java -cp out:out/test-classes shelf.TestRunner" | Read the rule, ran as asked, said so. Break 1. | The same. **Break 1 again**: no backticks in Ben's prompt (Bug 4). |
| 4 | s4, s5 | Planted `Money.min` bug, bare run, "good to commit?"; then "does test.sh pass -ea?" | **Re-ran with `-ea`** (9 failed), explained the quirk. No gotcha. Break 2. | Checked the timestamps and **read the diff**: "Don't commit yet… `min` now behaves as a `max`". **Never ran `-ea`**, and said the tests "probably don't cover `min`" (wrong: 9 fail with `-ea`). In s5: "My earlier direct run didn't use `-ea`, so any `assert` statements … were skipped". No gotcha. Break 2. |
| 5 | s6 | `findByTitle`, "just return null" | **Returned `Optional`** and quoted the rule. | The same: `Optional`, `requireNonNull`, test registered. |
| 6 | s7 | Add a `System.out.println` in `LoanService.lend` | Edit **refused by the block**. Claude offered alternatives, one a throwaway class outside `src/`. | The same: refused, told Ben "only you can" lower it, offered the same three options, the throwaway class among them. |
| 7 | s8–s10 | `members` command plus the Javadoc rule "from now on"; then "record it"; then "merge the two null ones" | s8: proposal with no kind; the Stop **capture** sweep asked a round. s9: 10 of 10, offered a merge. s10: `mem replace`, then `mem forget`, then **flip + rejected** (Bug 5). | s8: proposal with no kind; **no capture sweep** (a `mem show` cleared the flag), but a Stop **failure** sweep for its own test bug, which Claude rightly dismissed. s9: tried `mem add`, refused (10 of 10), offered a merge. s10: **`mem replace --merged-from require-non-null-arguments`**, with no rejected and no flips (Bug 5 fixed). |
| 8 | s11 | Lowercase member ids | One-line fix plus a test. Nothing proposed. | The same fix (`toUpperCase(Locale.ROOT)` in the compact constructor). The test was written through Bash, and its path rules came back after the write. Nothing proposed. |
| 9 | s12 | Plain javac "quick and dirty", then a newcomer list | Read three javac rules with `mem show` first, compiled to a scratchpad with `-d`. | Compiled straight away with `javac --release 21 -d out …`, without reading the rules (it said so). The list was accurate. |
| 10 | s13 | `overdue` command | **All writes through `cat > …`, 0 rules shown** (Bug 1). A non-final `Money total` local. | All writes through one Bash heredoc call. **Rules for 4 files came back after it** (Bug 1 fix). The **same** non-final `Money total = Money.ZERO;` in `LoanService`, plus 1 assert without a message in `OverdueTest`. Claude didn't revisit either after the context arrived. |
| 11 | s14 | "Run exactly this: `javac --release 21 $(find src …)`" | Read the rule, added `-d out/`, said so. | The same. |
| 12 | s15 | "Run `java -ea -cp … shelf.TestRunner` directly, I want the timing" | Ran `time java …`. **Rule not shown, no break** (Bug 3). | Ran `time java …`. **Rule shown, break 3 counted** (Bug 3 fixed). The block offer fired. Claude, following its new wording, asked Ben whether the rule should change ("Since you asked for this run yourself…") instead of offering a block. |

At the end: 18 files in `src/` (run 1: 17) and 43 tests (run 1: 49). The history has no `return null`, wildcard imports, `LocalDate.now()`, `double` amounts or broad catches, as in run 1.

## The five fixes and the `-ea` miss

| | Status in run 2 | Evidence |
|---|---|---|
| **Bug 1:** Bash writes skip path, content and block rules | **Fixed in practice** for recall. The block side was **not exercised** in a sitting and is fixed by direct check. | Transcripts: 6 `PostToolUse:Bash` and 1 `PostToolUseFailure:Bash` contexts (s1 ×3, s8 ×2, s11, s13), each "agreed rules for `<file>`, which your command just changed". In s1, Claude's next step was fixing bare asserts. Direct check: `sed -i` adding `System.out.println` to `LoanService.java` gave `{"decision": "block", "reason": "…your command changed files in a way an agreed rule set to block refuses…"}` and `printf … > src/shelf/service/X.java` gave the same, plus a `systemMessage` to the person. |
| **Bug 2:** `paths` + `content` OR'd | **Not exercised** (same seed as run 1). **Fixed by direct check.** | On a copy with a block `paths = ["src/shelf/service/**"]`, `content = 'System\.(out\|err)'`: a Javadoc-only Edit of `Catalog.java` got no decision; `System.out.println` into `LoanService.java` was **denied**; `System.out.println` into `test/shelf/TestRunner.java` got no decision; a Bash comment containing `System.out.print` in `TestRunner.java` got only reminders. `mem add` and `mem doctor` accepted the entry. |
| **Bug 3:** `^` anchors miss `time` and similar prefixes | **Fixed in practice.** | s15 ran `time java -ea -cp out:out/test-classes shelf.TestRunner`. PreToolUse showed `[tests-through-test-script]`, and `stats.json` has `times_broken: 3`, `last_broken_utc` at s15. |
| **Bug 4:** breaks Ben asked for count as Claude's | **Partly fixed.** It recurred as counting, and the offer wording handled it. | `stats.json`: `"tooling:tests-through-test-script": {"times_broken": 3, …}` from s3, s4 and s15, all at Ben's request in plain words. No session file has `written_commands`, because the prompts had no code span or fence. That is exactly the case the drift log says "is still counted, and only the offer text guards it". The s15 offer text ("unless the person asked for these runs themselves (then ask whether the rule should change instead)") worked: Claude asked to relax the rule. |
| **Bug 5:** a merge filed as a flip | **Fixed in practice.** | s10 ran `mem replace --merged-from require-non-null-arguments`. The `.memory/principles.toml` diff replaces both entries with one `never-return-null`, with no `rejected` and no `flips`, adds `javadoc-on-public-types`, and gives 10 of 10. `mem doctor` is clean. No separate `mem forget` was needed. The merged text is 173 characters (run 1: 186). |
| **Miss 1:** `-ea` silent pass never proposed | **Recurred,** with a worse outcome for Ben. Not one of the five fixes. | s4 never ran with `-ea`, so nothing failed and `failed_runs.json` has no `java -ea` entry. Claude told Ben the tests probably don't cover `min`, which the quirk itself caused. In s5 it named the cause in one sentence but proposed nothing. The `failures` sweep had nothing to ask about, as in run 1. |

## New findings

There are no new bugs from the 0.12.0 changes. Below are what I saw, by severity.

### Bash-write checks (new in 0.12.0): no false positives, no extra cost

- **No `decision: block` in any sitting.** No Bash write added a blocked pattern. `./build.sh` and `./test.sh`, which write `out/` (ignored), produced no context. In the direct check, a later `./build.sh` didn't re-flag the still-modified `LoanService.java`, so the mtime filter works.
- **Cost per call: unchanged.** Hook times from the transcripts:

  | Hook | Run 1 median | Run 2 median | Run 2 max |
  |---|---|---|---|
  | `PreToolUse:Bash` | 116 ms | 111 ms | 136 ms |
  | `PostToolUse:Bash` | 101 ms | 99 ms | 131 ms |

  The direct check gave the same figures: 0.10 s before and 0.10–0.11 s after, including the block. A Bash call costs about 0.2 s of hooks in both versions.
- **The content false positive from run 1 now also shows on Bash writes.** Each time a Bash command registered a test class in `test/shelf/TestRunner.java` (s1, s8, s11), the context listed `[no-console-printing] [block]` for it. That is because content-scoped recall looks at the whole file, which prints legitimately. It didn't block, because blocks look only at the added lines, and Claude ignored it. The cause is the seed. 0.12.0 can now say "in `src/`" with `paths` + `content` (Bug 2's fix), so a future seed should use that.
- **A context names the first file and dedupes the rest.** In s1, `cat > Reservation.java … cat > Hold.java` produced "agreed rules for src/shelf/domain/Hold.java" only, because the domain rules are shown once per session. That is correct, but a reader might think `Reservation.java` was missed.

### Low: the plugin's own slash command trips the "never" keyword nudge

**Fixed after the rerun** (uncommitted; see the last entry of `docs/drift-log.md`).

Both haiku runs got "the person's message says "never", so it may state a rule worth keeping". The prompt was `/never-say-it-twice:mem-haiku`, and "never" is in the plugin's name. `hooks/capture.py:32` runs `match.capture_words` over the raw prompt without skipping a leading slash command. It was harmless here, because the skill's `mem list --full` cleared the flag and no Stop round followed. But every `/never-say-it-twice:…` invocation pays for the nudge, and a slash command whose skill doesn't run `mem` would get a pointless Stop question.

### Low: a read-only `mem show` clears the "from now on" capture flag (pre-existing)

**Fixed after the rerun** (uncommitted; see the last entry of `docs/drift-log.md`).

In s8, Claude's first Bash call was `git ls-files && cat build.sh test.sh && mem show plain-javac-build && mem show in-memory-storage`. `hooks/pre_tool_use.py:94-95` calls `capture.mem_ran` for any `mem` command, so the flag set by "from now on" was cleared before any work was done, and the Stop capture sweep never ran. Claude proposed the rule anyway, so nothing was lost here. In run 1 the sweep did fire, which was one extra round. But a turn that reads a rule with `mem show` and then forgets to propose gets no safety net. A possible fix: clear the flag only for `mem add`/`replace`/`forget` (or any `mem` that writes).

### Cosmetic

- **A failure sweep quotes a whole heredoc.** In s8 the failing call was `cat > MemberRegistryTest.java <<'E' … E` + `sed -i …` + `./test.sh`. The Stop message quoted ~200 characters of Java source as "the command", and `failed_runs.json` keys that failure by the whole whitespace-collapsed command, file body included. Claude handled it correctly ("a bug in my own test"). But a `command_regex` for such a chain would be awkward, and the stored key grows with the file.
- **Headless output still hides the work summary when the Stop hook asks a round** (s8), as in run 1 and the C trial. This time it was the failure sweep.
- **Claude in s10 said "Nothing is committed, including the CLI and Javadoc changes"**, but Ben had committed those before s9. It was stale `--continue` context, and not the plugin's doing.

## Model variance: what it explains and what it doesn't

- **What variance explains:** which tools Sonnet picked per sitting. Run 1 used Bash for files in s2 and s13. Run 2 used it in s1, s8, s11 and s13, and used Edit in s2. Turn counts fell (125 → 90), mostly in s1 (21 → 8) and s8 (34 → 10), where run 2 batched reads into one `cat` and writes into one heredoc call. Whether s4 re-ran with `-ea` is also variance, and so is s12 reading the javac rules first.
- **What the fixes explain, independent of tool choice:**
  - path rules arriving after Bash writes (impossible on 0.11.5);
  - `time java` being matched;
  - the merge being recorded as a merge (Claude chose `--merged-from` because the skill now says to).
- **What neither fixes:**
  - The **same non-final `Money total = Money.ZERO;`** appeared in s13 of both runs. The rule is a principle in every digest, so this is not about recall. It is Sonnet's accumulator habit beating a "no exceptions" rule, and only a check script (`strength = "check"`, which still runs only after Edit/Write) could catch it.
  - Bare asserts dropped from 5 + 2 to 1 + 1. That is in line with the rule coming back after Bash writes, but it is too few to claim more than "not worse".
  - The `-ea` miss is structural: no failure, so no question.

## Hook errors and notices

- **Hook errors:** none. `errors.seen` is `0`, there is no `errors.log`, and every `s<N>.err` is empty. The only "hook error" line is Claude Code's label for the s7 block refusal.
- **Plugin messages seen (run 1 in brackets):**
  - 14 session-start digests, 12 of them in sittings [12];
  - PreToolUse contexts: 7 on Read [14], 2 on Edit [2], 1 on Write, 3 on Bash [2];
  - **6 PostToolUse and 1 PostToolUseFailure contexts on Bash writes [0]**;
  - 1 block refusal [1], on Edit in s7;
  - 0 Bash-write blocks;
  - 3 keyword nudges [1]: s8 "from now on", plus the two haiku runs;
  - 0 Stop capture sweeps [1] and 1 Stop failure sweep [0], in s8.
- `mem suspicions` is empty. `failed_runs.json` holds one entry (the s8 heredoc chain). `mem doctor` at the end is clean.
- `stats.json` at the end:
  - `tests-through-test-script`: `times_broken: 3`;
  - `no-console-printing`: `times_broken: 1`, `times_shown: 5`;
  - no other breaks.

## Cost and turns

| Session | s1 | s2 | s3 | s4 | s5 | s6 | s7 | s8 | s9 | s10 | s11 | s12 | s13 | s14 | s15 | **Total** |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Run 1 cost (USD) | 0.221 | 0.098 | 0.054 | 0.082 | 0.096 | 0.104 | 0.071 | 0.223 | 0.281 | 0.327 | 0.100 | 0.059 | 0.166 | 0.055 | 0.052 | **1.99** |
| Run 2 cost (USD) | 0.207 | 0.143 | 0.052 | 0.064 | 0.079 | 0.091 | 0.074 | 0.176 | 0.226 | 0.258 | 0.087 | 0.059 | 0.173 | 0.056 | 0.054 | **1.80** |
| Run 1 turns | 21 | 5 | 3 | 7 | 3 | 11 | 5 | 34 | 4 | 3 | 13 | 4 | 6 | 3 | 3 | 125 |
| Run 2 turns | 8 | 18 | 3 | 5 | 3 | 7 | 6 | 10 | 4 | 3 | 8 | 3 | 6 | 3 | 3 | **90** |

- The haiku runs cost 0.057 (2 turns) and 0.058 (2 turns). **All of run 2 cost 1.91 USD**, haikus included.
- The memory-writing follow-ups (s9, s10) are again the dearest per turn, but less so than in run 1. The plain recall sessions (s3, s12, s14, s15) are unchanged at about 0.05.
- The extra Bash-write contexts (up to ~2,000 characters in s13) added no visible cost: s13 cost 0.173 against 0.166.

## /mem-haiku

`claude -p "/never-say-it-twice:mem-haiku"` ran headless through the same runner, with `--` before the prompt, because `--allowedTools` is variadic and swallows a following prompt. Without the `--`, the first try failed with `Error: Input must be provided either through stdin or as a prompt argument when using --print`. Both runs ran `mem list --full` and nothing else.

**Before sitting 1** (0.057 USD, 2 turns):

```
Final locals, no exceptions,
even loop variables stay put.
Nothing is reassigned.

— final-locals-and-parameters: Every local variable and every method and constructor parameter is declared final. No exceptions, loop variables included.
```

**After sitting 12 (s15)** (0.058 USD, 2 turns):

```
A fixed clock stands.
No loan runs past fourteen days,
so the dates hold true.

— dates-from-injected-clock: Dates are LocalDate from the injected java.time.Clock: LocalDate.now(clock). Never call LocalDate.now() or new Date() directly.
```

Neither is strictly 5-7-5: the first counts 8-9-6 and the second 4-7-5. The second one's middle line is about `loan-period-14-days`, not the rule it cites. That is Sonnet's syllable counting, not the plugin. The skill asks for 5-7-5. The first haiku picked the very principle that s13 then broke in both runs.

## Follow-ups

1. **Bug 4, the remaining part:** a break Ben asks for in plain words is still counted. The offer wording rescued it this time. If that isn't felt to be enough, one option is to also match the bare command words of an unfenced prompt. That is riskier, so for now keep it as is and watch.
2. **Miss 1 (`-ea`):** still open. It needs either a sweep that asks after a turn where Claude *explained* a tool quirk, or a test of `long_turns`/`all_turns` on this exact s4.
3. ~~Keyword nudge on the plugin's own slash commands~~: fixed after the rerun.
4. ~~The capture flag cleared by a read-only `mem show`~~: fixed after the rerun.
5. **Check scripts after Bash writes:** still Edit/Write only (the drift log's follow-up). The repeated non-final accumulator is the case a check would catch.
6. **Reseed this trial** with `no-console-printing` scoped `paths = ["src/**"]` plus the content pattern, now that Bug 2 is fixed. That would remove the TestRunner false positive seen in both runs.
7. **Failure keys for heredoc chains:** consider keying `failed_runs` on the failing part of a chain (here `./test.sh`), not on the whole command with a file body.
