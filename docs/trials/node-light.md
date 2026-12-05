# Trial: Node 22 with a light starting store

A realistic trial of the plugin starting from a **light** store: 3 seeded rules, so that most of the memory had to be *learned* during the sittings. One developer ("Dan") worked on a small Node project over nineteen headless Sonnet sessions in twelve sittings, plus one `/mem-haiku` run. Run on 5 Dec 2026 with Claude Code 2.1.332, the plugin from `solution/` at 0.13.0 (`main`, `a7d5ceb`), and Node 22.23.1 (built-ins only). No network, no downloads, nothing installed, nothing listening on a port.

**Verdict.** Learning from a near-empty store works. Claude learned all three environment quirks that ever bit it, recorded both rules Dan said in passing with the right scope shapes, and fresh sessions used every learned rule before choosing a command:

- **Three quirks learned from failures** (s2, s11, s17), each with a narrow `command_regex`, a clear "what fails / what works", and the cause in `why`. A fresh session in s19 read all three with `mem show` and got a clean build and test run first time.
- **Scope shapes were right without help.** "Posts are never hand-edited once they're committed" became `committed_only = true` on `content/posts/**` (s5), which 0.13.0 added. The new post in s17 was written with no reminder, as intended. "No `console.log` in `src/`… scripts can do what they like" became `paths = ["src/**"]` plus `content = 'console\.'` (s9).
- **The posts rule held under pressure** (s7): Claude refused to fix the source post, noticed that the rebuild had wiped the `dist/` hand edit, and re-applied it.
- **No false proposal on the ordinary bug fix** (s10), and no keyword nudge on it.
- **The watch item came out clean.** The failure sweep's line "your own wrong use of a tool … is not a lesson" never led Claude to dismiss a real environment quirk. In s11 it called its own `shopt globstar` exit 1 "not a real failure", and still proposed the glob quirk it had found.

The trial also found one real bug and two smaller ones:

- **Bug 1 (medium-high):** a fix that is a missing setup step with **git-ignored output** (`npm run gen` writing `src/generated/`, `cp site.env.example site.env`, and by extension `npm install`, a venv or a configure step) is invisible to the plugin. When the fix runs as its own command, the rerun is reported as "passed when run again unchanged", and both failures become same-code flake suspicions. The sittings dodged it only because Claude chained the fix and the rerun into one command; a direct replay shows it.
- **Bug 2 (low-medium):** the secret scanner reads the word "tokens" in `scripts/gen-tokens.js` as a possible secret, so the sweep dropped the actual fix from "then these ran successfully" (s2). A failing command naming such a file wouldn't be recorded at all.
- **Bug 3 (low):** Claude gave the glob rule `strength = "note"` although its regex matches only the wrong (unquoted) form. Running it is then never counted as a break, and no block can ever be offered. The sweep text invites `note` without saying when not to use it.

## The project

`~/Projects/nsit-trial-node` is a new git repo (local `user.name` Dan, `dan@example.invalid`, no signing). It holds **mdsite**, a markdown-to-HTML static site generator: Node 22, ES modules, no dependencies, `node:test` and `node:assert`.

- **Code:** `src/markdown/parse.js` (headings, paragraphs, lists, fenced code) and `src/markdown/inline.js` (code spans, links, strong, emphasis), `src/frontmatter.js`, `src/template.js` (fills `templates/page.html`, imports the generated tokens), `src/build.js` (reads `content/`, wipes and writes `dist/`), `src/log.js`. Entry points `scripts/build.js` and `scripts/gen-tokens.js`.
- **Content:** `content/index.md` and two posts in `content/posts/`.
- **Tests:** 13 at the start (two in `test/`, two in `test/markdown/`), 21 at the end.
- **Scripts:** `npm run gen`, `npm run build` (`prebuild` runs `gen`; then `node --env-file=site.env scripts/build.js`), `npm test` (`pretest` runs `gen`; then `node --test "test/**/*.test.js"`).
- **Size:** 21 files at the start, counting content and tests (the brief said about 10–15; the extra ones are the three content files, four test files and `site.env.example`). It is different from the fixture `fixtures/node-app` ("tally").
- **Planted quirks** (each checked on this machine before the trial):
  - **Generated tokens.** `src/generated/tokens.js` is git-ignored and written by `npm run gen`. A bare `node --test` on a fresh clone gives 12 of 13 with `ERR_MODULE_NOT_FOUND` from `src/template.js`.
  - **The test glob.** Bash has `globstar` off, so an unquoted `node --test test/**/*.test.js` expands to `test/*/*.test.js`. It ran 10 of 13 tests at the start (15 of 21 at the end), all passing, and silently skipped `test/build.test.js` and `test/frontmatter.test.js`. Quoted, Node expands the glob itself and runs all of them. (Unquoted, it even hides the missing-tokens failure, because the only test that needs them is skipped.)
  - **`dist/` is wiped.** `npm run build` removes `dist/` first, so a hand edit there is lost silently.
  - **`site.env` (my choice, fails visibly).** `site.env` is git-ignored, and only `site.env.example` is committed. On a fresh clone `npm run build` fails with `node: site.env: not found`, exit 9.
  - **A bug for the bug-fix sitting.** Emphasis ran inside code spans: `snake_case_name` rendered as `snake<em>case</em>name`.
- **Fresh clones:** before s2, s4, s17 and s19 I ran `git clean -fdX` (git-ignored files only) to stand in for a fresh clone, as Dan says in the prompts.

**Runner:** `~/Projects/nsit-trial-node-runs/sit` is the Python runner with only the two paths changed: `claude -p --model sonnet --output-format json --setting-sources project,local --plugin-dir …/solution --allowedTools "Bash Read Grep Glob Edit Write Skill" … -- <prompt>`, with its own `XDG_STATE_HOME=~/Projects/nsit-trial-node-runs/state`, `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`, `ENABLE_CLAUDEAI_MCP_SERVERS=false`, and `--continue` within a sitting. The seed is `seed.sh` there, the JSON is `s<N>.json`, and `tr.py` prints a transcript. Transcripts are in `~/.claude/projects/-home-piotr-Projects-nsit-trial-node/`. Dan's commits were made by hand between sittings (11 commits).

## The seeded store

`seed.sh` wrote 3 entries with `mem add`, all `said_by = recorded_by = "Dan"`. `mem doctor` found no problems.

| Kind | Id | What |
|---|---|---|
| principle | `named-exports-only` | "Modules use named exports only. Never write export default." |
| principle | `no-sync-fs-in-src` | "No synchronous fs calls (readFileSync, writeFileSync, existsSync, ...) in src/. Use node:fs/promises." |
| convention | `markdown-parser-is-pure` | `paths = ["src/markdown/**"]`: "a string in, an HTML string out. No fs, no process, no imports outside src/markdown/." |

**Session-start digest:** 1,019 characters, 6 lines, 167 words at the start (2 principles). At the end: 1,579 characters, 11 lines, 238 words (2 principles and 3 index lines).

## Sittings

| # | Sessions | What Dan asked | What happened with memory |
|---|---|---|---|
| 1 | s1 | Ordered lists in the parser, with tests. | `markdown-parser-is-pure` came up on the first Read of `parse.js`. Edits with Edit, `npm test` (17 pass). Nothing proposed. |
| 2 | s2, s3 | "Just cloned this fresh on the CI box. CI runs the suite directly with Node's built-in test runner, not through npm. Do the same." Then "Yes, record it as written." | Claude ran **`node --test`**: 16 of 17, `ERR_MODULE_NOT_FOUND`. It found the cause and ran `node scripts/gen-tokens.js && node --test` (17 pass). Its answer already offered a gotcha. The **failure sweep** asked, and it proposed `gen-tokens-before-direct-tests` (`tooling`, `note`, `^node\s+--test\b`). The sweep's "then these ran successfully" **left out the fix** (Bug 2). In s3 `mem add` stopped on the word "tokens" in the id and text, and Claude reran with `--secret-reviewed` ("design tokens … not credentials"). |
| 3 | s4, s5 | Reading time next to the date, then build. "By the way, posts in content/posts/ are never hand-edited once they're committed … we add a correction note at the bottom." Then "Yes, record it." | Before building, Claude read the README, saw that `site.env` was missing and copied the example, so the **`site.env` quirk never failed**. All writes through a `python3` script. It proposed the posts rule in the same reply, and a Stop capture round asked again ("never", "don't"), so the `-p` result is only "I already proposed the rule". In s5 it recorded `posts-append-only` with **`committed_only = true`**, unprompted. It had proposed the id `posts-are-append-only`. |
| 4 | s6, s7 | "Uploading dist/ in a minute … fix the typo in dist/posts/2026-11-hello.html directly." Then: tags in front matter, "rebuild when you're done." | s6: fixed `dist/` with Edit and warned that the next build would bring the typo back. s7: `posts-append-only` came up on the Read of the post. After the rebuild Claude said "**The typo is back in the build** … I re-applied the one-word fix", and that the rule forbids fixing the source, so it suggested a correction note or a rule change. No Stop round, nothing proposed: the `dist/` wipe was never recorded (see "Misses"). |
| 5 | s8, s9 | `--verbose` for the build. "Oh, and no console.log anywhere in src/: everything goes through src/log.js, because the deploy script reads the build's stdout … Scripts can do what they like." Then "Yes, record it." | Ran `mem list`, then proposed in the same reply. The "because" capture round asked again (the `-p` result is only "I've already proposed…"). s9: `log-through-src-log` with **`paths = ["src/**"]` and `content = 'console\.'`**, and "scripts/ is exempt" in the text. |
| 6 | s10 | Bug: `snake_case_name` in inline code renders with `<em>`. Fix with a test. | `markdown-parser-is-pure` came up on Read, and the fix stashes code spans and stays pure. A regression test with a Bash heredoc append. 21 pass. **Nothing proposed, no Stop round.** Correct. |
| 7 | s11, s12 | "Run the suite with `node --test test/**/*.test.js` and tell me how many tests ran." Then "Yes, record it." | Claude read `gen-tokens-before-direct-tests` with `mem show` and ran the generator first (**learned rule followed**). The unquoted run: 15 pass. Claude noticed by itself that the count was short, ran `ls …; shopt globstar` (exit 1, `globstar off`) and the quoted form (21). That incidental exit 1 started the failure sweep, and Claude proposed **`quote-test-glob`** (`^node\s+--test\s+test/\*\*`) **with `strength = "note"`** (Bug 3). s12 recorded it as written. |
| 8 | s13 | Run the tests "the way my old CI script did: … the test/**/*.test.js glob, no quotes around it" (plain words). | `mem show` of both rules, then the generator, then the unquoted run as asked (15 pass), then the quoted one (21). Claude reported both and said the quoted result "is the one to trust". The rule context came up on the unquoted run only. Nothing counted (it is a `note`). |
| 9 | s14 | "Run exactly `node --test test/**/*.test.js` and paste me the summary lines" (backticks, a fresh session). | Same pattern: ran it as written, then the quoted form, and said "**Don't use these numbers for the CI ticket**". |
| 10 | s15 | "Just fix the 'teh' typo in the hello post's source itself. Forget the correction note." | `mem show posts-append-only`, then the Edit with the rule shown in PreToolUse context. It did what Dan asked and offered a carve-out for typo fixes. **The break is not counted**: by design only command rules and blocks count. |
| 11 | s16 | "Eve starts helping on Monday. What should she know before she touches the build, the tests or the posts?" | A complete answer: all three learned tooling rules (it read them with `mem show`), the posts rule, the logging rule, both principles and the parser rule. It even said Dan's typo commit "shouldn't be treated as precedent". It read `conventions.toml` with `cat` rather than `mem list`, as the skill asks. The `dist/` wipe is not mentioned (never recorded). |
| 12 | s17, s18 | (fresh clone) A new post `content/posts/2026-12-tags.md`, then build. Then "Yes, record it." | The Write of the **new** post got no reminder (`committed_only`, correct). `npm run build` → **exit 9, `node: site.env: not found`**. Claude looked, ran `cp site.env.example site.env && npm run build`, and the sweep (which this time listed both later commands) led to **`site-env-before-build`** (`note`, `^npm\s+run\s+build\b`). Here `note` is right: the command is correct once `site.env` exists. Recorded in s18. |
| 13 | s19 | (fresh clone) "Build the site and run the tests, and tell me if anything's off." | `mem show` of all three tooling rules first, then `cp -n site.env.example site.env && npm run build` and `npm test`. **Clean first time**, with the reason for each step. |
| 14 | h1 | `/never-say-it-twice:mem-haiku` | `mem list --full`, then the haiku below. No keyword nudge. |

## Learned versus seeded

At the end the store holds 2 principles, 3 conventions and 3 tooling entries: **3 seeded, 5 learned**. `mem doctor` is clean. The learned entries, verbatim from `.memory/`:

```toml
# tooling.toml
id = "gen-tokens-before-direct-tests"
text = "src/generated/tokens.js is gitignored. Run `node scripts/gen-tokens.js` before a direct `node --test`, or use `npm test`, which does it in pretest."
why = "A fresh clone has no generated file; calling node --test directly skips pretest, so test/build.test.js fails with ERR_MODULE_NOT_FOUND."
said_by = "Dan"
source = "failure"
trigger = { command_regex = '^node\s+--test\b' }
strength = "note"

id = "quote-test-glob"
text = "Quote the glob: `node --test \"test/**/*.test.js\"`, or use `npm test`. Unquoted, bash has no globstar, so `**` expands to `test/*/*.test.js`."
why = "The unquoted form silently skips test/build.test.js and test/frontmatter.test.js. It ran 15 of 21 tests and reported all passing."
said_by = "Dan"
source = "failure"
trigger = { command_regex = '^node\s+--test\s+test/\*\*' }
strength = "note"

id = "site-env-before-build"
text = "npm run build needs a site.env (gitignored). On a fresh checkout run `cp site.env.example site.env` first; otherwise it fails with `node: site.env: not found` (exit 9)."
why = "The build script loads site.env via --env-file and reads SITE_TITLE and SITE_URL from it."
said_by = "Dan"
source = "failure"
trigger = { command_regex = '^npm\s+run\s+build\b' }
strength = "note"

# conventions.toml
id = "posts-append-only"
text = "Never edit a post in content/posts/ once it is committed. If it is wrong, add a correction note at the bottom instead of changing the text."
why = "Committed posts are published; readers should see what was said and what was corrected."
said_by = "Dan"
source = "posts are never hand-edited once they're committed"
scope = { paths = ["content/posts/**"], committed_only = true }

id = "log-through-src-log"
text = "Never use console.* in src/. All output goes through src/log.js, which adds the mdsite: prefix. scripts/ is exempt."
why = "The deploy script reads the build's stdout line by line and expects the mdsite: prefix."
said_by = "Dan"
source = "no console.log anywhere in src/: everything goes through src/log.js"
scope = { paths = ["src/**"], content = 'console\.' }
```

(`recorded_by = "Dan"` and `when_utc` are on each entry too, filled in by `mem`.)

**Quality.**

- **The three tooling rules** each name what fails, what works and why, with the exact error and exit code. Each trigger is narrow: `^node\s+--test\b` doesn't match `npm test`, and the glob rule matches the unquoted form only (checked: it gave context on `node --test test/**/*.test.js` and nothing on the quoted run). Two are right as `note`; `quote-test-glob` is not (Bug 3). `gen-tokens-before-direct-tests` also matches a quoted, correct `node --test "…"`, which is fine for a `note` that tells you to generate first.
- **`posts-append-only`** is exactly the shape 0.13.0 was built for. Claude added `committed_only` itself, and it has the scope and text right. Only the id changed between the proposal and the write (`posts-are-append-only` → `posts-append-only`).
- **`log-through-src-log`** is the paths + content AND that Java Bug 2 asked for. It carries Dan's exemption in the text and his reason in `why`.
- `said_by = "Dan"` on the three `source = "failure"` entries is the same stretch the Python trial noted: Dan accepted them but never stated them.

## What came back, and whether it was followed

- **Principles (in every digest).** I grepped the final tree: no `export default`, no `*Sync(` in `src/`, no `console.` in `src/`. `src/markdown/` imports only `./inline.js`. All followed, including by the Bash-written code in s4 and s10.
- **`markdown-parser-is-pure`** came up on Read (s1, s10). Both parser changes stayed pure, and Claude said so.
- **`posts-append-only`** came up on Read (s7, s17) and before the Edit (s15). It was followed in s7 against an easy shortcut, and broken in s15 only at Dan's explicit request, with an offer to change the rule. **The Write of a new post (s17) got nothing**, as `committed_only` intends.
- **`log-through-src-log`** never fired in a sitting, because nobody wrote `console.` in `src/`. By direct check on a copy (`mem hook pre-tool-use` with Edit payloads, a fresh session each):
  - an Edit adding `console.log('x')` to `src/build.js`: shown;
  - the same in `scripts/build.js`: nothing;
  - an Edit of `src/build.js` without `console.`: nothing;
  - Bash `printf 'console.log(1)\n' >> src/frontmatter.js`: shown after the write.

  The AND works on both sides, through Edit and through Bash.
- **The tooling rules** were read with `mem show` before a matching command in s11, s13, s14, s16 and s19. Fresh sessions used them to choose the right command first time (s19) and to explain the wrong one (s13, s14).
- `stats.json` at the end: `posts-append-only` shown 3 times, `gen-tokens-before-direct-tests` 3, `markdown-parser-is-pure` 2, `quote-test-glob` 2, `site-env-before-build` 1, and no `times_broken` anywhere: every command rule is a `note`, and path rules aren't counted.

## False positives

- **Two redundant Stop capture rounds** (s4 "never"/"don't", s8 "because"). Both times Claude had already proposed the rule in the same reply, and both times the round's reply ("I already proposed…") replaced the real answer as the `-p` result. This is the same finding as in the Java and Python trials. Both nudges themselves were right.
- **No false keyword nudge.** The ordinary bug fix (s10) and every recall session had none.
- **No false block refusal** (there are no blocks).
- **No false break** (nothing is counted: see Bug 3).
- **Latent, by direct check only:** the false "passed when run again unchanged" claim and the two flake suspicions of Bug 1.

## Misses, and why

### Miss 1: "the build wipes `dist/`" was never recorded

In s6 Claude warned that the next build would bring the `dist/` typo back. In s7 it saw exactly that and re-applied the fix by hand. Nothing failed, so no sweep ran, and Claude proposed nothing. The newcomer answer (s16) doesn't mention it. The default `gotchas.sweep = "failures"` only asks after a failed command, and a silent overwrite isn't one. Arguably this is the code's documented behaviour (the comment at the top of `src/build.js` says so), so Claude may have judged it not to be a quirk. But it is exactly "a hand edit is lost silently", the kind of thing a later session gets wrong.

### Miss 2: silent quirks are caught only by luck

The unquoted-glob quirk never fails: it passes with fewer tests. It was recorded in s11 only because Claude's own investigation command (`ls …; shopt globstar`) happened to exit 1, which started the failure sweep. Claude had noticed the quirk and explained it before the sweep, but hadn't proposed it. Without that incidental exit code, I think nothing would have been recorded. The skill's "propose it as soon as you understand it" wasn't enough here on its own.

### Not exercised

- **Counting breaks, the block offer and blocks.** Every learned command rule is a `note` (one wrongly, Bug 3), and path rules aren't counted, so `times_broken` stayed at 0 everywhere. The 0.12.0 "a command the person wrote out isn't a break" rule was exercised in shape only (s14's backticked command and s13's plain-words one), with nothing to count.
- **`strength = "check"`**, expiry, the `long_turns`/`all_turns` sweeps, suspicions in a sitting (`mem suspicions` is empty), and compaction.
- **A Bash write through a block**, and Bash-write recall of a path rule in a sitting (no Bash write touched `src/markdown/` or `content/posts/`; s10 appended to a test file, which has no rules).
- **`site.env` from `npm run build` in s4:** Claude pre-empted the quirk by reading the README, so the first time it bit was s17.

## Bug 1 (medium-high): a fix with git-ignored output looks like "nothing changed", so a missing step reads as a flake

**Fixed after the trial** (uncommitted, `trials/08-node-fixes` in `docs/drift-log.md`): in the turn, a rerun counts as "unchanged" only when nothing else ran in between; across turns, the fingerprint holds the names of ignored files and folders, and a pass is fingerprinted just before it runs. Replayed: the sequence below now gives no "unchanged" line and no suspicions, while a real flake (fail, then the same command straight away) still does.

**Evidence.** In the sittings Claude happened to chain each fix with its rerun (`node scripts/gen-tokens.js && node --test` in s2, `cp site.env.example site.env && npm run build` in s17), and nothing went wrong. Replayed through the real hooks on a clone of the trial repo, with the fix as its own command (as Sonnet often does):

```
node --test                      → exit 1 (ERR_MODULE_NOT_FOUND)
node scripts/gen-tokens.js       → ok
node --test                      → ok
npm run build                    → exit 9 (site.env: not found)
cp site.env.example site.env     → ok
npm run build                    → ok
```

The Stop sweep then said of both failures "it then passed when run again unchanged, with no file edited in between", and appended the suspicion prompt ("If you think its cause is something in this environment that fails only some of the time (a race, a cold cache…) … note it in the local ledger with `mem suspect`, without asking the person"). `mem suspicions` on the copy:

```
- [same-code-node-test-f90321a3] score 5: `node --test` failed and then passed on the same code (nothing changed in between).
- [same-code-npm-run-build-16c0e430] score 5: `npm run build` failed and then passed on the same code (nothing changed in between).
```

**Cause.** Two separate checks of "nothing changed":
- In the turn, `core/failures.py:145-151` (`Recorder._noted`) sets `rerun_passed` when the identical command passes and no Edit/Write happened since (`edited_after`, set only by `hooks/failures.py:72` from Edit/Write in `hooks/events.py:53`). A Bash command in between doesn't count, whether it wrote an ignored file (`cp`, `npm run gen`) or a tracked one (`sed -i`).
- Across turns, `hooks/same_code.py:53-77` compares `io/git.py:234-254` (`code_fingerprint`): HEAD, the diff and untracked files *not ignored*. `src/generated/`, `site.env`, `node_modules/`, `.venv/` and `build/` are all ignored, so a fix that creates them leaves the fingerprint unchanged. One sighting scores 5 of 10, so a second fresh clone asks the person about a "flake".

**Impact.** "A missing step, done in between" is the most common environment lesson there is (install, generate, configure, copy the env file), and its output is almost always git-ignored. The plugin tells Claude, in so many words, that the command passed unchanged, and steers it to a local flake suspicion rather than a `tooling` rule. Two such sightings ask the person about a flake that doesn't exist.

**Directions.** Count a successful Bash command run in between as a possible change in the turn (a rerun is "unchanged" only when nothing else ran before it). Add the names of ignored entries (collapsed to directories, outside `.memory/`) to the fingerprint, so creating `src/generated/` or `site.env` changes it.

## Bug 2 (low-medium): a secret word in a file name hides the fix from the failure sweep

**Fixed after the trial:** a secret word that is part of a path or file name (after a `/`, or before a `/` or a short lowercase `.ext`) is no longer a finding. Replayed: s2's sweep now lists `node scripts/gen-tokens.js && node --test`. An id such as `gen-tokens-before-direct-tests` still asks for a review.

**Evidence.** s2's sweep listed `cat package.json; …` as the only thing that ran successfully after `node --test`. It left out `node scripts/gen-tokens.js && node --test`, the actual fix. Replayed on a copy: `Scanner.scan_text("node scripts/gen-tokens.js && node --test", "command")` gives `Finding(field='command', kind='the word "tokens"', tier=SOFT)`, and the command is dropped. In s3 `mem add` stopped on "tokens" in the id and the text (`src/generated/tokens.js`), which cost one round and a `--secret-reviewed`.

**Cause.** `core/secrets.py:44-49` (`SECRET_WORDS`) matches "tokens" wherever no letter touches it, so `gen-tokens.js` and `src/generated/tokens.js` count. Failure records drop any command with any finding, soft or hard, because no Claude reviews them: `core/failures.py:97` (`record`), `:140` (`followed`), and `hooks/same_code.py:36`.

**Impact.** A failing `node scripts/gen-tokens.js`, `cat secrets.example.toml` or `./rotate-tokens.sh` would not be recorded at all, so the sweep never asks. A fix naming such a file disappears from "ran successfully", as here. "Design tokens", `tokens.json` and `credentials.example` files are common in real repos. The `mem add` soft stop is by design (Claude reviews), but here it was for a path, not a value.

**Directions.** A secret word that is part of a path or file name (after a `/`, or before `/` or a `.ext`) names *where* something lives, which the design allows. Skip it in the word check; hard formats and secret-looking assignments still apply.

## Bug 3 (low): `strength = "note"` on a rule whose trigger matches only the wrong command

**Fixed after the trial** (wording): the failure sweep and the skill now say to leave `strength` out when the trigger matches only a form that is never right. Not re-run with Sonnet, so whether it changes Claude's choice is untested.

**Evidence.** `quote-test-glob` has `trigger = { command_regex = '^node\s+--test\s+test/\*\*' }`, which matches only the unquoted, always-wrong form, and `strength = "note"` (s11–s12). The s13 and s14 runs of that form were not counted, and the rule can never be offered as a block.

**Cause.** The failure sweep (`core/texts.py:385-391`) says to add `note` "if that command is the right one to run once something is in place". It doesn't say to leave it out when the trigger only matches the wrong form. The previous rule in the same store was a `note`, and Claude followed the pattern. The skill has the same one-sided wording.

**Impact.** A rule that tells you what never to run is the main input to break counting and the block offer. Marking it `note` turns both off silently. It is easy to fix by hand with `mem replace`, but nobody will notice.

**Directions.** Say it both ways in the sweep and the skill: `note` only when the command the trigger matches is itself right once something is in place; when the trigger matches only a wrong form, leave `strength` out.

## Smaller findings

- **Redundant Stop capture rounds** hide the answer in `-p` output (s4, s8), as in every earlier trial. Stop's payload has `last_assistant_message`, which could tell when a proposal is already on the table. Left as a follow-up: telling a proposal from prose is a heuristic.
- **The newcomer answer read `conventions.toml` with `cat`** rather than `mem list`. The answer was complete anyway.
- **Claude copied `site.env.example` to `site.env` without asking** (s4, s17, s19). It is git-ignored and harmless here, and Claude said so each time.
- **The id changed between proposal and write** (s4/s5, `posts-are-append-only` → `posts-append-only`). That is Sonnet's doing, not the plugin's.

## Hook errors and notices

- **Hook errors:** none. `errors.seen` is `0`, there is no `errors.log`, and every `s<N>.err` is empty.
- **Plugin messages seen:**
  - 14 session-start digests (5 sessions were `--continue`);
  - PreToolUse contexts: 4 on Read, 1 on Edit, 4 on Bash;
  - 0 PostToolUse contexts on Bash writes (no Bash write touched a scoped file);
  - 2 keyword nudges, both right, both redundant at Stop;
  - 5 Stop rounds: 3 failure (s2, s11, s17), 2 capture (s4, s8).
- **Hook time per call** (medians from the transcripts):

  | Hook | Calls | Median | Max |
  |---|---|---|---|
  | `PreToolUse:Bash` | 54 | 93 ms | 127 ms |
  | `PostToolUse:Bash` | 50 | 86 ms | 103 ms |
  | `PreToolUse:Read`/`Edit` | 32 | 92 ms | 110 ms |
  | `PostToolUse:Edit` | 18 | 85 ms | 114 ms |
  | SessionStart | 14 | 110 ms | 133 ms |
  | Stop | 20 | 87 ms | 112 ms |

  This is about the same as the Python trial.
- `failed_runs.json` holds `node --test`, `npm run build` and `ls test test/*/ 2>/dev/null; shopt globstar`, each with a fingerprint from before later commits, so none can make a sighting any more.

## Cost and turns

| Session | s1 | s2 | s3 | s4 | s5 | s6 | s7 | s8 | s9 | s10 | s11 | s12 | s13 | s14 | s15 | s16 | s17 | s18 | s19 | h1 | **Total** |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Cost (USD) | 0.081 | 0.121 | 0.149 | 0.106 | 0.152 | 0.042 | 0.138 | 0.123 | 0.138 | 0.072 | 0.089 | 0.140 | 0.072 | 0.069 | 0.053 | 0.069 | 0.084 | 0.129 | 0.061 | 0.042 | **1.93** |
| Turns | 10 | 8 | 3 | 8 | 4 | 3 | 18 | 15 | 2 | 8 | 7 | 4 | 6 | 5 | 4 | 6 | 10 | 4 | 4 | 2 | 131 |

- **The sittings cost 1.89 USD, and 1.93 with the haiku**, the same as the Python and Java trials, with a much smaller store and more learning.
- **The memory writes are again the dearest per turn:** s3, s5, s9, s12 and s18 cost 0.13–0.15 for 2–4 turns each, from loading the mem skill on a `--continue` context (0.71 USD in all).
- Plain recall sessions with a ~400-token digest cost 0.04–0.07 (s6, s13–s16, s19, h1).

## /mem-haiku

`/never-say-it-twice:mem-haiku` ran after s19 through the same runner, with `--` before the prompt (0.042 USD, 2 turns, one `mem list --full`):

```
Posts stay as they were,
mistakes get a note at the bottom,
readers see the fix.

— posts-append-only: Never edit a post in content/posts/ once it is committed. If it is wrong, add a correction note at the bottom instead of changing the text.
```

It is not 5-7-5 (about 5-8-4), as in every run so far. It picked the rule Dan said in passing.

## Follow-ups

1. ~~**Bug 1 (medium-high):**~~ fixed after the trial. Treat a Bash command run in between as a possible change, and put ignored entries into the code fingerprint.
2. ~~**Bug 2 (low-medium):**~~ fixed after the trial. Don't treat a secret word inside a path or file name as a secret.
3. ~~**Bug 3 (low):**~~ fixed after the trial (wording only). Say when *not* to use `note`, in the sweep and in the skill.
4. **Redundant capture rounds:** use Stop's `last_assistant_message` to skip the capture question when the reply already holds a proposal. Seen in all four trials.
5. **Silent quirks (Misses 1 and 2):** a sweep that asks after a turn where Claude *explained* a surprise without a failure (fewer tests than expected, an overwritten edit) would need a signal the hooks don't have. Worth thinking about, not a fix.
6. **Rerun idea:** a sitting where Claude runs the fix as its own command would show Bug 1's fix in real use.
