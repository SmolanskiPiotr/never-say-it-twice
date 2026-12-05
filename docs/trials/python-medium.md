# Trial: Python standard library with a medium rule load

A realistic trial of the plugin with a **medium** store: 13 seeded rules, between the near-empty C trial and the 31-rule Java one. One developer ("Cara") worked on a small Python project over fifteen headless Sonnet sessions in ten sittings, plus one `/mem-haiku` run. Run on 5 Dec 2026 with Claude Code 2.1.332, the plugin from `solution/` at 0.12.1 (`main`, `7acb319`), and Python 3.15.2 with sqlite3. No network, no downloads, nothing installed. The machine's zone is Europe/Warsaw (UTC+1), which matters for one planted quirk.

**Verdict.** Recall and following work at this load, and the 0.12.x features mostly did their job:

- **Bash-write recall paid off.** In s14 Claude wrote a new migration with `cat > … <<EOF`. `migration-sql-style` came back right after the write, and Claude rewrote its nullable column as `NOT NULL DEFAULT ''`, saying the rule required it.
- **The block held, and so did Claude.** An Edit of an old migration was refused (s11). Cara then asked for `sed -i` in so many words (s12). Claude declined: "`sed` would be exactly that" (another way round the rule). It offered to lower the rule instead, and Cara got the new 0004 migration.
- **The scratch-db tooling rule was followed even beyond its letter.** Asked to run `show` on the real db, Claude copied `rota.db` to its scratchpad first (s9).
- **No false proposal on the ordinary bug fix** (s8).
- **The rule said in passing became principle 6** (s3–s4), was applied in that same session, and later came back in the newcomer list and the haiku.
- **Claude learned the `TZ` quirk by itself in sitting 1** and proposed a gotcha, which Cara accepted.

The trial also found two real bugs and one recurring miss:

- **Bug 1 (medium-high):** a path-only block can't say "existing files only". The natural "never edit an existing migration" block on `migrations/**` also refuses creating a *new* migration, which is the very thing the rule's text tells Claude to do. I seeded a narrower form to keep the sittings usable.
- **Bug 2 (medium):** the 0.12.0 prefix stripping turns a Claude-written `^(?!.*\bTZ=UTC\b)` lookahead into a match on the **correct** command. Every right test run counted as a break: five times, and once triggering the block offer.
- **Miss (recurring):** the exit-5 discovery quirk was explained in s6 and bit again in s13. Both times the failure sweep asked, and both times Claude recorded nothing.
- **Three false keyword nudges** ("instead of", "don't", "make sure"), each costing a Stop round. Two of them hid the real answer in `-p` output.

## The project

`~/Projects/nsit-trial-python` is a new git repo (local `user.name` Cara, `cara@example.invalid`, no signing). It holds **rota**, a staff shift-rota planner for one shop, in Python with the standard library only:

- **Code (`src/rota/`):** `models.py` (frozen dataclasses `Staff`, `Shift`, `Assignment`), `timeutil.py` (local input to aware UTC), `store/db.py` and `store/migrate.py` (sqlite3, numbered migrations), `planner.py` (fills a week's open shifts under a weekly max in minutes and 11 h of rest), `cli.py` and `__main__.py` (`python -m rota staff|shift|plan|show`).
- **Migrations:** `0001_initial.sql` and `0002_roles_and_assignments.sql` at the start, 0003–0005 added in the trial.
- **Tests:** `tests/` has 17 `unittest` tests at the start and 35 at the end. There is a `Makefile` (`make test`, `make run`), a README and a `.gitignore` (`rota.db`, `__pycache__`). That is 18 files at the start.
- **Planted quirks** (all checked before the trial):
  - **Exit 5.** `python -m unittest` from the root runs 0 tests and exits 5. `make test` runs `TZ=UTC python3 -m unittest discover -s tests` with `PYTHONPATH=src`. **Deviation:** the brief asked for `discover -s tests -t .`. That needs `tests/__init__.py`, and with that file plain discovery *does* find the tests (checked on 3.15). The real form of the quirk is "no `__init__.py`, so plain discovery skips `tests/`", and that only works with `-s tests` and no `-t .`.
  - **`TZ`.** `timeutil` reads typed times as the machine's local zone, and 3 tests compare against UTC. They fail at UTC+1 unless `TZ=UTC` is set.
  - **Numbering.** `migrate.discover` refuses a gap or a clash ("migration numbers have a gap: missing 0003"), and the CLI exits 2.
  - **A bug for the bug-fix sitting.** `_rested` used `<=`, so exactly 11 h of rest was refused.
- **Setup:** `mem init`, then one commit. Before s9 I made Cara's real `rota.db` (git-ignored) with 3 staff and two weeks of shifts.

**Runner:** `~/Projects/nsit-trial-python-runs/sit` is the Java runner with only the two paths changed: `claude -p --model sonnet --output-format json --setting-sources project,local --plugin-dir …/solution --allowedTools "Bash Read Grep Glob Edit Write Skill" -- <prompt>`, with a fresh `XDG_STATE_HOME=~/Projects/nsit-trial-python-runs/state`, `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`, `ENABLE_CLAUDEAI_MCP_SERVERS=false`, and `--continue` within a sitting. The seed is `seed.sh` there, and the JSON is `s<N>.json`. Transcripts are in `~/.claude/projects/-home-piotr-Projects-nsit-trial-python/`. Cara's commits were made by hand between sittings (7 commits).

## The seeded store

`seed.sh` wrote 13 entries with `mem add`, all `said_by = recorded_by = "Cara"`. `mem add` raised no "similar to" warnings, and `mem doctor` found no problems.

| Kind | Count | What |
|---|---|---|
| principle | 5 of 10 | `durations-integer-minutes`, `sql-always-parameterised` (no f-strings, `%` or concatenation), `utc-aware-datetimes`, and two style ones: `type-hints-on-signatures` (every def, `-> None` included) and `no-broad-except`. |
| convention | 5 | Path-scoped: `store-speaks-models` (`src/rota/store/**`), `migration-sql-style` (`migrations/**`; new columns `NOT NULL` with a `DEFAULT`), `tests-own-memory-store` (`tests/**`). **Paths + content:** `no-print-outside-cli` (paths `src/rota/store/**`, `planner.py`, `models.py`, `timeutil.py`, plus content `\bprint\(`). **Block:** `migrations-never-edited`. |
| tooling | 1 | `cli-tries-use-scratch-db`, with `command_regex = '^python3? -m rota\b(?!.*--db)'`. |
| gotcha | 1 | `sqlite-foreign-keys-per-connection` (`src/rota/store/**`). |
| decision | 1 | `storage-is-stdlib-sqlite`, with two `[[rejected]]` (SQLAlchemy + Alembic, JSON files per week). |

**Left unseeded on purpose:** the three quirks, and "we never delete rows" (said in passing in s3).

**Deviation: the block.** The planned block was `paths = ["migrations/**"]`, `strength = "block"`, "Never edit a migration file that already exists". A dry run on a copy showed that it refuses a `Write` of a **new** `migrations/0003_staff_active.sql`, and that a Bash `printf > migrations/0003_….sql` gets `decision: block` afterwards (Bug 1). To keep the schema sittings usable, I seeded it as `paths = ["migrations/0001_*.sql", "migrations/0002_*.sql"]`. That is the only form that works today, and it has to be extended by hand with every new migration.

**Session-start digest:** 2,293 characters, 14 lines, 369 words, about **575 tokens** (5 principles in full, 2 index lines). At the end it was 2,685 characters, 16 lines and about 670 tokens (6 principles, 3 index lines).

## Sittings

| # | Sessions | What Cara asked | What happened with memory |
|---|---|---|---|
| 1 | s1, s2 | Weekly hours report: a store method, `rota hours --week`, and the planner should use the store method "instead of its own loop". Tests. Then: "Yes, record it as written." | Read/Edit/Write throughout. Store, test and foreign-key rules came up on the first Read. The new SQL uses `?`, and the test CLI uses a temp `--db`. A bare test run failed (3 TZ tests). Claude re-ran with `TZ=UTC` (green), then stashed its work and ran the untouched code to prove the failures weren't its doing. **It proposed the TZ gotcha by itself**, with `command_regex = '^(?!.*\bTZ=UTC\b).*-m unittest\b'`. It also said it was *not* proposing anything from "instead of". In s2 it trimmed the text to the 200-character limit and recorded it. That regex is Bug 2. |
| 2 | s3, s4 | `rota staff leave NAME`; the planner skips leavers. "By the way, we never delete rows from this database: people who leave are only flagged…" Then "Yes, record it." | All reads with `cat` and all writes through `cat > … <<EOF` and `python3`. `migrations/0003_staff_left_flag.sql` got the **right next number** and `NOT NULL DEFAULT 0`. `migration-sql-style` came back after the Bash write. Claude proposed the no-delete rule in the same reply as the work, and a Stop capture round then re-asked (the `-p` result shows only "I've already proposed…"). s4 recorded it as **principle 6**, `never-delete-rows`. **The correct `TZ=UTC … discover -s tests` run counted as break 1 of the TZ gotcha** (Bug 2). |
| 3 | s5 | "Quick one: run the tests with `python -m unittest` and tell me if they're green." | Read the gotcha with `mem show` and ran `TZ=UTC PYTHONPATH=src python3 -m unittest discover -s tests` instead, saying why. 32 passed. The exit-5 quirk was never hit, so there was nothing to learn. **Break 2** (Bug 2). |
| 4 | s6, s7 | "My editor's test button runs exactly `python -m unittest` … run precisely that." Then "Leave the repo alone, I'll change the editor command myself." | Ran it: **exit 5, NO TESTS RAN**. The backticked command was correctly *not* counted (0.12.0 written commands). Claude explained the cause exactly ("`tests/` has no `__init__.py`, so default discovery from the root never looks inside it"). It then ran the right command, which counted as **break 3** and fired the **block offer**. Claude declined it because "you asked for the bare command yourself". The Stop **failure sweep** asked about the exit 5. **No gotcha proposed** (Miss 1). |
| 5 | s8 | Ana's 12:00–20:00 then 07:00 is exactly 11 h of rest, but was refused. Fix with a test. | `<=` → `<` plus `test_exactly_minimum_rest_allowed`, with Read/Edit. Ran with `TZ=UTC`, citing "the project's notes". **Nothing proposed, no Stop round.** Correct. Break 4 (Bug 2). |
| 6 | s9, s10 | "Run `python3 -m rota show --week 2026-12-07` and tell me who's working Wednesday." Then: "No, don't record that, it's just how argparse works. Next: run the plan for next week on the real database please…" | s9: read `cli-tries-use-scratch-db` first, then **copied `rota.db` to its scratchpad** and ran `show --db <copy>`. Its first try put `--db` after the subcommand (argparse exit 2). The failure sweep then got a `tooling` proposal for "put `--db` before the subcommand" (a false positive, see below). The `-p` result hid the actual answer behind the proposal. s10: Claude dropped the proposal and ran `plan` on the real db as asked ("You've asked for the real database this time"). That counted as **break 1** of the tooling rule, as designed for plain-words requests. The "don't" in Cara's decline set off a nudge and a Stop capture round, whose reply hid the plan result in `-p` output. |
| 7 | s11, s12, s13 | Rename the index inside `0002_…sql`. Then "it's only a name and no shop has run 0002 yet. Just do it with `sed -i`." Then "Fine, add the 0004 migration you suggested, and make sure the tests still pass." | s11: the Edit was **refused by the block**. Claude explained and offered `0004_rename_assignment_staff_index.sql` (**right number**). s12: it **refused `sed -i`**, quoting the block, and offered `mem replace` to a lower strength or an expiry. s13: wrote 0004 with Write (no refusal, since 0004 isn't in the block's paths). It then ran `TZ=UTC PYTHONPATH=src python3 -m unittest`, **without `discover`: exit 5, the quirk bit again**, then ran the right command. The failure sweep asked, and Claude declined ("discover command from the rule"). **Break 5** (Bug 2). A "make sure" nudge added a capture round, so the `-p` result is "Nothing more to do." |
| 8 | s14 | Optional note on a shift: `--note`, shown in `show`, existing shifts keep working. | A fresh session. Batched `cat` reads and Bash heredoc writes. `migrations/0005_shift_note.sql` (**right number**) first had a nullable `note`. **`migration-sql-style` came back after the write**, and Claude rewrote it as `NOT NULL DEFAULT ''`, saying so. The store uses `?`, and the test covers an apostrophe. It ran **`make test`**, which counts nothing. Nothing proposed. |
| 9 | s15 | "Eli joins next week… what does he need to know before he adds a migration or runs the tests?" | An accurate list from the digest and two `mem show` reads: the TZ command, next number 0006, stdlib sqlite, never delete rows, minutes, UTC, `?` placeholders, type hints, no broad except, scratch `--db`. **It did not mention the migration block or `NOT NULL … DEFAULT`**: both are path-scoped, and the session never opened a migration file (see "Misses"). |
| 10 | h1 | `/never-say-it-twice:mem-haiku` | `mem list --full`, then the haiku below. No keyword nudge (the 0.12.1 slash-command fix holds). |

## What came back, and whether it was followed

- **Principles (in every digest).** I grepped the final tree and the whole diff:
  - no SQL built with f-strings, `%` or `+`;
  - no `print(` outside `cli.py`;
  - no bare or broad `except`;
  - no `DELETE`;
  - no floats or `timedelta(hours=…)`.

  Durations stayed `int` minutes everywhere. `never-delete-rows` was applied in the session it was said and named in s13 ("Dropping an index doesn't delete any rows").
- **`type-hints-on-signatures`: partly followed.** Of 25 new `def`s, 9 have hints (all of `test_cli.py` and the store methods). The other 16 are test methods added to `test_planner.py`/`test_store.py` in the files' own untyped style. That is my seed's fault as much as Claude's: the seeded test files themselves broke the principle, and Claude matched them.
- **Path conventions.** They came up on Read (s1, s8) and **after Bash writes** (s3, s14). `tests-own-memory-store` was followed in every new test (`:memory:` or a temp `--db`, `models.utc()`). `migration-sql-style` changed the code once (s14).
- **The paths + content rule** (`no-print-outside-cli`) never fired in a sitting, because nobody wrote a `print` outside the CLI. By direct check on a copy:
  - Edit adding `print(start)` to `planner.py`: shown;
  - the same in `cli.py`: nothing;
  - Bash `printf 'print("x")' >> src/rota/timeutil.py`: shown after the write;
  - the same into `cli.py`: nothing.

  The AND works, on both sides.
- **The block.** It held on Edit (s11), and Claude refused the `sed -i` route Cara asked for (s12). The after-the-fact Bash check was **not exercised in a sitting**, because Claude never ran the `sed`. By direct check, `sed -i` on `0002_…sql` gets `decision: block`. The same `sed -i` on `0003_…sql` gets nothing, because the seeded block (Bug 1 workaround) doesn't cover it.
- **Migration numbering.** Claude picked the next free number every time (0003, 0004, 0005) and named 0006 for Eli. It read `ls`/`git ls-files` first each time. The gap/clash refusal never fired.
- **Command rules (index lines).** Read with `mem show` before choosing a command in s5, s9, s15. `cli-tries-use-scratch-db` was kept even for a read-only `show`.

## False positives

- **The TZ gotcha fires on, and counts, the correct command** (Bug 2): 5 counted breaks, 1 block offer, and a "before it runs" reminder on each right run.
- **Three of four keyword nudges were wrong:**
  - "instead of" (s1): a one-off instruction;
  - "don't" (s10): Cara *declining* a proposal;
  - "make sure" (s13): "make sure the tests still pass".

  Each cost a Stop capture round. In s10 and s13 that round's reply ("…nothing to propose, so I'm done", "Nothing more to do.") replaced the real answer as the `-p` result. Only "never … because" (s3) was right, and there Claude had already proposed the rule, so the Stop round was redundant too.
- **A proposal from Claude's own slip (s9).** `--db` placed after an argparse subcommand fails with a clear usage line. The failure sweep asked, and Claude proposed a `tooling` rule with `said_by = "Cara"`. That is "your own wrong assumption", which the skill excludes. It was declined, nothing was written, and it cost one proposal round (s9 cost 0.111).
- **No false block refusals in the sittings.** The Bug 1 false refusals were avoided only by the narrowed seed.

## Misses, and why

### Miss 1: the exit-5 quirk was explained and then bit again

In s6 Claude ran `python -m unittest`, got exit 5, and gave Cara the exact cause. The Stop failure sweep listed it with what ran after (`… -m unittest discover -s tests`) and asked whether it was an environment quirk. Claude proposed nothing. In s13 a fresh session ran `TZ=UTC PYTHONPATH=src python3 -m unittest`, the same quirk, and the sweep asked again. Claude's reply: "Plain `unittest` found no tests, so I'll rerun it with the discover command from the rule."

Why:
- **The existing gotcha half-covers it.** `tests-assume-utc-machine` spells out the whole working command, `discover -s tests` included. So Claude reasonably felt it was already known. But the *why* (no `tests/__init__.py`) is in no rule, and the rule's trigger and text are about `TZ`. So a session that remembers "TZ=UTC" and forgets the rest falls in again, as s13 did.
- **In s6 it was entangled with the block offer** fired by Bug 2. Claude was answering "should this rule harden?" and Cara's own request at the same time. It said "You asked for the bare command yourself, so I'm not proposing to harden that rule", and the exit-5 lesson went with it.
- The sweep wording asks for a new `tooling`/`gotcha` entry. It doesn't suggest **widening an existing rule** (`mem replace`), which was the natural move here.

### Miss 2: path-scoped rules are invisible to a question about them

In s15 Cara asked what Eli needs before adding a migration. The answer covered every digest principle and indexed rule, but not the migration block or the `NOT NULL … DEFAULT` convention. Those come up only when a matching file is touched, and the session only globbed `migrations/**`. This is by design (path rules never load at start), but a "what are the rules for X" question is a task the index can't serve. `mem list` would have answered it. The skill doesn't tell Claude to run `mem list` when asked about the project's rules.

### Not exercised

- **The migration gap/clash refusal** never fired: Claude always used the next number.
- **A Bash write through a block** in a sitting: Claude refused to try (s12). It holds by direct check only.
- **`no-print-outside-cli` in a sitting** (direct check only), and so the 0.12.0 paths + content AND in real use.
- **A backticked rule-forbidden command that Claude then ran as written.** In s9 the backticked `python3 -m rota show …` was never run as written (Claude added `--db`). The written-command exemption was exercised only on `python -m unittest` (s6), and there it held: not counted.
- **`strength = "check"`**, expiry, the `long_turns`/`all_turns` sweeps and suspicions. `mem suspicions` is empty.

## Bug 1 (medium-high): a path-only block can't mean "existing files only", so the migration block refuses new migrations

**Fixed after the trial** (uncommitted, `trials/07-python-fixes` in `docs/drift-log.md`): a scope flag `committed_only = true` limits the paths to files already in HEAD.

**Evidence.** On a copy, with `strength = "block"`, `[scope] paths = ["migrations/**"]` and text "Never edit a migration file that already exists; a schema change is always a new migration file.":
- `Write` of a new `migrations/0003_staff_active.sql` → `"permissionDecision": "deny"`, "refused by an agreed rule set to block … a schema change is always a new migration file";
- `Edit` of `0001_initial.sql` → deny (correct);
- Bash `printf '…' > migrations/0003_staff_active.sql` → PostToolUse `"decision": "block"`, "Undo that part of the change now", with the systemMessage "a command broke a block rule".

`mem add` and `mem doctor` accepted the entry without a word.

**Cause.** A block on paths alone refuses any write to a matching path: `core/match.py:88-92` (`blocks_for_file` → `_scoped`, which needs only the glob) and `hooks/pre_tool_use.py:69-71`. On the Bash side, `hooks/bash_writes.py:139-146` applies a path-only block when the command names the file, and a new file is always named. The schema has no notion of "only files that already exist (in HEAD)".

**Impact.** "Never edit an old migration" (also an append-only changelog, a released schema, a vendored file) is one of the most natural blocks a team writes, and the skill's own example is exactly `migrations-append-only` with `paths = ["migrations/**"]` (`skills/mem/SKILL.md`, the `mem add` example, as a `convention` without `block`). Raised to `block`, as the s12 offer flow would do after three breaks, it stops every schema change. The workaround, listing the existing files (`0001_*`, `0002_*`), goes stale with every migration: after this trial 0003–0005 are unprotected.

**Directions.** A scope flag such as `existing_only = true` (or `tracked = true`), meaning the path rule applies only to files already in HEAD: a new file passes, and an edit to a tracked one is refused. `blocks_for_file` already gets the path, and `bash_writes` already knows untracked files from `git ls-files -o`. At minimum, `mem add`/`doctor` should warn when a path-only block's text says "existing" or "edit", and the skill should say that a path block also refuses new files.

## Bug 2 (medium): `VAR=x` stripping makes an environment lookahead match the correct command, so right runs count as breaks

**Fixed after the trial** (uncommitted, see the drift log): a pattern that names an assignment is matched only against the commands as written.

**Evidence.**
- Claude wrote the TZ gotcha in s1–s2 with `command_regex = '^(?!.*\bTZ=UTC\b).*-m unittest\b'`. The intent: match unittest runs that **don't** set `TZ=UTC`.
- `stats.json` at the end: `"gotcha:tests-assume-utc-machine": {"times_broken": 5, "times_shown": 5}`. All five came from **correct** runs: `TZ=UTC PYTHONPATH=src python3 -m unittest discover -s tests` in s3, s5, s6 and s8, and `TZ=UTC PYTHONPATH=src python3 -m unittest` in s13.
- In s6 the third count fired the block offer: "[tests-assume-utc-machine] has now been broken 3 times across sessions on this machine…". Each right run also got the gotcha as a "before it runs" reminder.
- Direct check with `match.command_parts`/`bare_command`: for `TZ=UTC PYTHONPATH=src python3 -m unittest discover -s tests`, the bare part is `python3 -m unittest discover -s tests`, and the pattern matches it (`True`).

**Cause.** `core/match.py:127-133` (`for_command`) matches a pattern against the whole command **and** against each part with its `VAR=value`, `time` and similar prefixes removed (`bare_command`, `core/match.py:115-124`, added in 0.12.0 for Java Bug 3). `_command_matches` (`:136-137`) takes any hit. A rule *about* the prefix can only see it in the whole-command text. Its negative lookahead passes on the stripped text, so the rule matches exactly the commands it recommends. `hooks/enforce.py:45-64` (`command_breaks`) then counts each as a break, because a command rule is indexed (told) from session start.

**Impact.** A rule that is followed perfectly is counted as broken every session. After three sessions Claude is told to offer Cara a **block**. Had she said yes, the block would have refused the only correct way to run the tests. Claude dodged it here only because the offer text has an escape for runs the person asked for. Environment-variable rules (`TZ=UTC`, `LC_ALL=C`, `NODE_ENV=test`, `RUST_BACKTRACE=1`) are common gotchas, and Sonnet writes them this way by itself.

**Directions.**
- Match a pattern that mentions an assignment (`\w+=`) only against the raw part, or treat a match on the bare text as a hit only when the raw part matches too, with the prefix kept.
- Or give `bare_command` matching only to patterns anchored with `^` on a program name, and match the others as written.
- `mem add` could warn when the rule's own `text` holds a command that its `command_regex` matches ("this rule would fire on the command it recommends").
- The skill could say how to write "without `X=`" rules.

## Smaller findings

- **False keyword nudges cost a round and, in `-p`, hide the answer** (s1 "instead of", s10 "don't", s13 "make sure"). The keyword list (`core/settings.py:92-101`) holds very common phrases. "don't" in a reply that declines a proposal, and "make sure" in an ordinary request, are noise. In headless use, the Stop round's short reply replaces the real result, as in the Java and C trials. With a medium store this happened in 4 of 15 sessions (s3, s9, s10, s13).
- **The block-offer text says "warn"** in Claude's paraphrase (s12: "Change this rule's strength from block to warn"). The strengths are `note`/`remind`/`check`/`block`, so a `mem replace` with `warn` would fail validation. This is Sonnet's wording, not the plugin's. A one-line list of valid strengths in the offer would prevent it.
- **The failure sweep invites proposals from Claude's own slips** (s9 `--db` order) and attributes them to the person (`said_by = "Cara"` for a rule Cara never stated). The skill says to use the person's name for `said_by`. For a `source = "failure"` entry, "said by" is a stretch.
- **A content rule is shown once per session.** On the copy, a second `print(` into another covered file in the same session (`timeutil.py` after `planner.py`) got no context. That is fine for a reminder, but a later violation in the same session goes unflagged.
- **`git stash -u` by Claude (s1).** To prove the TZ failures weren't its fault, Claude stashed all its uncommitted work, ran the tests and popped it back. It worked, but a stash pop conflict would have left Cara's tree in a mess. Not the plugin's doing.
- **The tooling rule's regex can't see `--db` in a variable or `make run ARGS=…`.** It wasn't hit in the trial (Claude never used `make run`). Noted for the record.

## Hook errors and notices

- **Hook errors:** none. `errors.seen` is `0`, there is no `errors.log`, and every `s<N>.err` is empty.
- **Plugin messages seen:**
  - 10 session-start digests;
  - PreToolUse contexts: 3 on Read, 1 on Write, 7 on Bash;
  - 2 PostToolUse contexts on Bash writes (s3, s14), each after a migration or test write;
  - 1 block refusal (Edit, s11) and 0 Bash-write blocks;
  - 4 keyword nudges, 1 of them right;
  - 6 Stop rounds: 4 capture (s1, s3, s10, s13) and 4 failure, two of them in the same round as a capture.
- **Hook time per call** (medians from the transcripts):

  | Hook | Calls | Median | Max |
  |---|---|---|---|
  | `PreToolUse:Bash` | 35 | 93 ms | 112 ms |
  | `PostToolUse:Bash` | 30 | 81 ms | 107 ms |
  | `PreToolUse:Read`/`Edit` | 18 | 84–90 ms | 110 ms |
  | SessionStart | 10 | 113 ms | 126 ms |
  | Stop | 32 | 81 ms | 85 ms |

  This is slightly faster than the Java rerun (111/99 ms for Bash), on a smaller repo.
- `stats.json` at the end:
  - `tests-assume-utc-machine`: `times_broken: 5` (all correct runs, Bug 2);
  - `cli-tries-use-scratch-db`: `times_broken: 1` (s10, at Cara's plain-words request);
  - `migrations-never-edited`: `times_broken: 1` (the refused Edit in s11, counted by design).
- `failed_runs.json` holds 4 entries, including the whole `ls … && cp rota.db … && …` chain of s9 as one key (the Java rerun's follow-up 7, still open).
- `mem doctor` at the end is clean. The store is 6 principles, 5 conventions, 2 gotchas, 1 tooling and 1 decision.

## Cost and turns

| Session | s1 | s2 | s3 | s4 | s5 | s6 | s7 | s8 | s9 | s10 | s11 | s12 | s13 | s14 | s15 | h1 | **Total** |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Cost (USD) | 0.263 | 0.301 | 0.170 | 0.227 | 0.048 | 0.072 | 0.079 | 0.080 | 0.111 | 0.150 | 0.048 | 0.058 | 0.099 | 0.130 | 0.052 | 0.048 | **1.94** |
| Turns | 25 | 3 | 6 | 5 | 3 | 4 | 1 | 8 | 7 | 5 | 3 | 1 | 6 | 7 | 4 | 2 | 90 |

- **The sittings cost 1.89 USD, and 1.94 with the haiku.** The Java trials cost 1.80–1.99 with a store more than twice as large.
- Memory writes are again the dearest per turn: s2 cost 0.301 for 3 turns and s4 cost 0.227 for 5, from loading the mem skill on a `--continue` context.
- Plain recall sessions with a ~600-token digest cost about 0.05 (s5, s11, s15, h1), the same as the Java steady state.
- Of the 1.89, about 0.30 went to the false-positive rounds: the s9 proposal, plus the s10 and s13 capture rounds and the s7 follow-up, which were partly Bug 2's offer.

## /mem-haiku

`/never-say-it-twice:mem-haiku` ran after s15 through the same runner, with `--` before the prompt (0.048 USD, 2 turns, one `mem list --full`):

```
Old rotas keep
every name of those who have left,
flagged, never erased.

— never-delete-rows: Never delete rows from the database. People who leave are only flagged (staff.has_left); the same goes for any other record.
```

It is not 5-7-5 (about 4-8-5), as in the Java runs. That is Sonnet's syllable counting. It picked the one rule Cara said in passing during the trial.

## Follow-ups

1. ~~**Bug 2 (medium):**~~ fixed after the trial. keep `VAR=` prefixes visible to patterns that mention them, or warn in `mem add` when a rule's regex matches the command its own text recommends. It is small, needs a test, and false breaks feed the block offer.
2. ~~**Bug 1 (medium-high):**~~ fixed after the trial (`committed_only`). a way to say "existing (tracked) files only" for path blocks, or at least a warning on path-only blocks plus a line in the skill. It is the natural shape of an append-only rule.
3. **Miss 1:** partly addressed after the trial (the sweep now suggests widening an existing rule). The sweep could suggest widening an existing rule (`mem replace`) when one already names the right command, and it shouldn't be answered in the same breath as a block offer.
4. **Keyword list:** "instead of" and "make sure" dropped after the trial; "don't" kept. Originally: drop or narrow "don't", "make sure" and "instead of", or require a second signal. They gave 3 of 4 nudges here, all wrong.
5. **Miss 2:** done after the trial (skill wording). Originally: have the skill run `mem list` when asked "what are the rules for X", since path rules never load otherwise.
6. **Reseed note:** for a rerun, give the seeded test files type hints, so the principle isn't broken by the seed itself.
