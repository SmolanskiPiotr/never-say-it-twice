# never-say-it-twice

A Claude Code plugin that gives Claude a **project memory**: it keeps what was agreed while you work, along with why, who said it and where it applies. It brings each rule back at the moment it matters, notices when a rule has stopped being true, and blocks a rule that keeps being broken.

> **Status: hackathon entry (deadline 9 Dec 2026).** All six jobs and the planned extensions work; see [docs/plan.md](docs/plan.md) for how it was built and [docs/drift-log.md](docs/drift-log.md) for where it differs from the plan.

## How it works

- **Rules live in your repo**, in `.memory/`, one TOML file per kind: principles, decisions, conventions, gotchas, tooling and constraints. They're reviewed like code and shared with your team. Every entry records **why**, **who said it** (`said_by`), **who accepted it** (`recorded_by`), **when** (in UTC) and **where it applies**.
- **Claude proposes, you decide.** When you state a rule in passing ("never edit a merged migration, because…"), Claude proposes an entry in the chat. Nothing is written until you say yes.
- **Rules come back where they belong.** Hooks load the principles and a short index at session start. A rule scoped to a folder, a kind of file or a command shows up only when Claude touches that folder, file or command.
- **Rules end.** A rule can expire when a date passes, when a branch is merged (with a merge commit; fast-forward and squash merges aren't seen), or when the code it's about is gone. Rules that point at code that has moved are flagged as stale. Expired rules are proposed for removal, never removed silently.
- **Failures teach.** When a command fails and a different one then works, Claude proposes a gotcha, so the next session doesn't repeat the mistake.
- **Instructions stay clean.** Changing a rule keeps its id: the old wording moves to a short `rejected` list with why it was dropped, and a `flips` count shows a topic that keeps changing. Claude says so when a rule you propose was turned down before. `/mem doctor` finds what has gone wrong in the memory and proposes a fix for each.
- **Broken rules get blocked.** A rule that keeps being broken is offered as a hard block, which stops the tool call instead of reminding again. A file Claude writes through Bash (`sed -i`, a heredoc) gets the same rules after the command; a block it breaks there can't be stopped in advance, so Claude is told to undo that change. A rule can also point to a check script; a new or changed script never runs until you approve it on your machine.
- **Language-agnostic.** The scripts only match paths, text, commands and exit codes. Claude turns a rule's meaning into the cheapest exact trigger when the rule is written.

Details: [docs/design-notes.md](docs/design-notes.md) (what and why) and [docs/architecture.md](docs/architecture.md) (how).

## Install

Requirements: Claude Code, **Python 3.8 or newer** as `python3`, and a **git repository** with `git config user.name` set, on macOS or Linux. Projects without git aren't supported yet. Nothing else to install: the one library used (`tomli`, only on Python < 3.11) is vendored.

In Claude Code:

```
/plugin install never-say-it-twice --marketplace SmolanskiPiotr/never-say-it-twice-starter
```

**Updating:** run `claude plugin update never-say-it-twice@never-say-it-twice`, or turn on auto-update for the marketplace. Each release raises the version in `solution/.claude-plugin/plugin.json`.

## Commands

| Command | What it does |
|---|---|
| `/mem` | status: rules per kind against each kind's budget, and any problems in the files |
| `/mem doctor` | looks over the whole memory and changes nothing: rule files a merge broke (and how to put them back from each side), rules a merge mixed, duplicate ids, unused or missing check scripts, stale anchors and paths, secret-looking lines, settings problems; proposes a fix for each |
| `/mem init` | sets up `.memory/` in this repo |
| `/mem history <id>` | one rule's story from git: each change, who made it and why, newest first |
| `/mem forget <id>` | remove a rule (after you agree); git keeps its history |
| `mem trust [<script>]`, in your own terminal | list check scripts and their state; approve one (you type `yes` to confirm, so only you can) |
| `/principles`, `/gotchas` | read-only lists |
| `/mem-haiku` | a haiku from your rules (just for fun) |

Day to day you don't need any of them: say "remember that…" or "forget the billing freeze" and Claude handles it.

In auto mode, Claude Code's safety check may block Claude's `mem forget` as a destructive action, even after your yes. Run it yourself at Claude's prompt with `! mem forget <id>`, or allow it with a permission rule such as `Bash(mem forget:*)`.

## What it writes, and where

| Where | What | Who writes it |
|---|---|---|
| `.memory/*.toml` (in git) | the rules, one file per kind | `mem`, only after you accept a proposal in the chat |
| `.memory/settings.toml` (in git) | limits and keywords, overriding built-in defaults | `/mem init`, then you |
| `.memory/checks/` (in git) | check scripts (`<id>.py`), only for rules that need one; you're told before one is written | Claude, after you accept |
| `.memory/.gitignore` (in git) | keeps the lock file and temp files out of git | `/mem init` |
| `CLAUDE.md` (in git) | one small block between marker comments, pointing to `.memory/`; nothing outside the markers is touched | `/mem init` |
| `${XDG_STATE_HOME:-~/.local/state}/never-say-it-twice/<repo-id>/` (your machine only) | the check-script trust list (`trust.json`), usage stats (`stats.json`: how often each rule was shown or broken), session files (which rules Claude was shown, whether a turn may hold a rule worth keeping, failed commands with the end of their output and the commands that ran after them, every line checked for secrets first), an error log (`errors.log`), the suspicions ledger (`suspicions.json`: intermittent failures Claude is watching, each a name, a sentence and counts, every field checked for secrets first), commands that failed with the fingerprint of the code they failed on (`failed_runs.json`: the command as run and a hash, no output) | the hooks and `mem` |

Rule files merge like any file: when two branches change the same kind file, git shows a normal conflict, and you keep both sides' rules. (An earlier version set `merge=union`; it mixed rules into broken files. `mem init` removes it, and `/mem doctor` flags it and walks through the repair.)

The trust list lives outside the repo on purpose: a cloned repo can't approve its own scripts. A check script runs only after you approve its exact content in your own terminal, with the command Claude's notice gives you (`python3 <plugin>/bin/mem trust .memory/checks/<id>.py`); a changed script stops running until you approve it again. Approving asks you to type `yes` at a terminal, which Claude's Bash tool doesn't have. On top of that, the plugin refuses Claude's `mem trust`, any command of Claude's that names `trust.json`, and its file edits in the state folder. These stop Claude approving by habit or on a planted instruction. They are not a sandbox: Claude runs as you, and Claude Code's permission prompts are the real boundary (see [Safety and privacy](#safety-and-privacy)). Check paths may hold only letters, digits, `.`, `-` and `_`, so the command you're given to paste can't carry anything else.

## Uninstall

1. Remove the plugin, and the copy of this repo that Claude Code keeps for the marketplace:

   ```
   claude plugin uninstall never-say-it-twice@never-say-it-twice
   claude plugin marketplace remove never-say-it-twice
   ```

2. In each repo where you ran `/mem init`, delete the block between `<!-- never-say-it-twice:start -->` and `<!-- never-say-it-twice:end -->` in `CLAUDE.md`, or the whole file if `mem init` created it. Without the plugin the block only tells Claude to ignore it, but it still takes up room in every session. Then commit.
3. Keep `.memory/` if you want the rules as plain, readable notes (TOML with the why, who and where of each). Otherwise remove it with `git rm -r .memory` and commit; git keeps its history either way. Teammates who still use the plugin share this folder and the `CLAUDE.md` block, so agree on it first.
4. Delete the local state: `rm -rf "${XDG_STATE_HOME:-$HOME/.local/state}/never-say-it-twice"`. It holds only this machine's trust list, usage stats, session files, error log and suspicions ledger, one folder per repo. Uninstalling doesn't remove it, because it lives outside Claude Code's plugin folders.

Nothing else is written: no global settings, no shell profile, no background process.

## How hard it looks for gotchas

A gotcha is a non-obvious quirk of your environment that will bite again, every time or only sometimes: a post-build step that rejects a legitimate `#if DEBUG`, a framework that initialises children before parents, two build steps that race. Claude usually finds one by working out why something didn't behave as expected, often with nothing failing. How hard the plugin asks it to look is one setting in `.memory/settings.toml`:

```toml
[gotchas]
sweep = "failures"         # failures | long_turns | all_turns
long_turn_tool_calls = 10  # for long_turns
```

| Level | When Claude is asked at the end of a turn | Cost |
|---|---|---|
| `failures` (default) | only when a command failed and something ran after it | nothing extra: only turns that already had a failure |
| `long_turns` | also turns with at least `long_turn_tool_calls` shell commands and file edits | one short extra round for Claude on those turns |
| `all_turns` | also every turn with a shell command or file edit | one short extra round on almost every turn |

The higher levels suit people who'd rather spend tokens than miss a quirk. They don't make Claude hunt: at every level the question is "did you **confirm** a lasting cause this turn, and what's the evidence?", "no" is the expected answer, a guess counts as no, and Claude is told not to investigate just to answer. When the answer is yes, you still see a proposal and decide, as with every rule. The person-facing side is the same at every level: nothing is recorded without your yes.

### Quirks that cause no failure

At the default level, a quirk that makes nothing fail is rarely learned. Examples are a test file the runner never collects, stale build output that inflates a test count, or a cache that serves old numbers. Nothing starts the end-of-turn question, so a rule is proposed only if Claude offers one on its own, and that varies from run to run. Measured on six earlier trial projects with Sonnet ([docs/recall.md](docs/recall.md)):

| Quirk | Noticed | Recorded | Followed later |
|---|---|---|---|
| visible (something fails) | 6/6 | 5/6 | 6/6 |
| silent (nothing fails) | 2/5 | 0/5 | — |

A rerun of the silent cells a day later recorded 3/5 at the same level, so treat these as a range, not a rate.

If you spot one, saying "remember that" works like any stated rule. The higher levels were tried on the same five tasks. `long_turns` never asked its question, because no turn was long enough. `all_turns` asked it, but each time Claude had already proposed the quirk. So neither has yet been seen to catch one that would otherwise be missed.

### Commands that hide their exit code

Claude often runs a build as `./build.sh; echo "EXIT: $?"` or pipes it into `tail`. Either way the shell reports success, so a failed build would never reach the plugin. When a command echoes its own exit code (`$?` or `${PIPESTATUS[…]}`) and that code isn't 0, the plugin treats it as the failure it was. A pipe that prints no code stays invisible, and the `CLAUDE.md` block asks Claude to run builds and tests as plain commands. The measurements behind this are in [docs/rnd/masked-exit-codes.md](docs/rnd/masked-exit-codes.md): it raised the failures seen in headless runs from about 25% to 60%.

### Failures that come and go

Some quirks bite only sometimes: two build steps race and one wins three times in four. One failure that passes on a rerun is almost always noise, so the plugin doesn't ask you about it. When Claude thinks a failure has a lasting cause but only shows some of the time, it notes a *suspicion* in a small ledger on your machine (`mem suspect`), without asking. Nothing is shared, and nothing goes into `.memory/`.

- **A command that fails and later passes on the same code is a sighting by fact:** no judgement, no question. "The same code" means the same HEAD, uncommitted diff and untracked files, and the same set of ignored files and folders by name (a generated module, `site.env` or `node_modules/` appearing is a change, so running a missing setup step counts as a fix). What is *inside* ignored files doesn't count, and a pass is compared as the code was just before it ran, so the build output it writes itself isn't a change. With more untracked files than `git.fingerprint_untracked_max` (200), the code counts as unknown and nothing is compared. A pass after a change counts as a fix, not a flake. A pipe's pass proves nothing. In testing, this was the one approach that got flaky tests into the ledger, with no false entries from real bugs ([docs/rnd/same-code-flakes.md](docs/rnd/same-code-flakes.md)).
- Each sighting adds `flake_weight` (5) to its score. Each clean run of a matching command takes 1 away. Piped commands never count as clean, because their exit code is the last command's. With the defaults, a failure rarer than about 1 run in 6 fades away by itself, while a 1-in-4 race reaches the threshold at about its 4th sighting. Nothing ages by date: a month without runs changes nothing.
- At `raise_at` (10), Claude asks you once whether to look into it now. If you say no, it starts over, and has to climb twice as high before you're asked again. You're asked at most one such question per session.
- A flaky failure reaches the ledger when Claude reruns the command in the same turn, which it usually does. A failure that is only reported ("do the tests pass?" → "no") and never rerun in that turn isn't noted. Telling Claude "that test is flaky" works as with any rule. Tested in [docs/rnd/lone-failures.md](docs/rnd/lone-failures.md).
- At most `kept` (20) suspicions are kept; when the ledger is full, the lowest score is dropped. `questions = "off"` keeps the ledger but never asks. `mem suspicions` lists them, and `/mem` shows how many there are.

```toml
[suspicions]
flake_weight = 5
raise_at = 10
kept = 20
questions = "on"   # on | off
same_code = "on"   # on | off: sightings from "failed, then passed on the same code"
commands_watched = 50
```

## Safety and privacy

- **No network calls and no model calls.** The plugin's scripts never connect anywhere. All the thinking is done by your own Claude session.
- **Secrets are kept out, as far as a scanner can.** Every write is scanned in two tiers. Known key formats and long random strings **refuse the write**, with no redacting and no override. Words like "password" or "token", or `NAME=value` with a secret-looking name, stop the write until Claude has read that field for its meaning. A password written in plain words, like `it is "adam111"`, is caught there, because no pattern can catch it. Claude tells you which field looked like what, never repeating the value. A rule already in `.memory/` that looks like it holds a key (a hand edit, a teammate's commit) is kept away from Claude: the hooks leave it out, `mem list` and `mem show` withhold it, and you're told which entry it is. It is a safety net, not a guarantee: an unusual credential format, an encoded value or one split across fields can get past the patterns, and a soft finding is passed on Claude's word (`--secret-reviewed`). Rules are short and reviewed in your diffs like any other file; read them there.
- **Rules are repo content, and Claude is told so.** Anyone who can commit can write a rule, just as they can write the repo's `CLAUDE.md`, which Claude Code loads anyway. So treat `.memory/` changes in review like code. Claude is told that rules only cover how to work on the code: a rule that asks it to send data out, reveal secrets, approve a check script, or change permissions, hooks or the plugin's state is not a rule, and Claude reports it to you instead. That instruction lowers the risk of a planted rule; no text can rule it out. Claude Code's permission prompts and your review of `.memory/` changes are what stop it.
- **No background processes.** Every hook runs, finishes and exits, with a time limit.
- **Fails open, loudly.** If a hook breaks or runs out of time, your work isn't blocked: memory is skipped for that call and you see a one-line `never-say-it-twice: …` notice. Only a rule you made a block, or the guard on approving check scripts, can stop a tool call.

## Repository layout

```
solution/          the plugin (what gets installed)
  bin/mem            the one command; hooks, skills and Claude all call it
  lib/nsit/          the code: a pure core and thin adapters
  vendor/            tomli, pinned by hash in vendor/requirements.txt
docs/              design notes, architecture, plan, Claude Code facts, drift log, rules checklist
fixtures/          small apps of our own for scenario tests: Bookshelf (C#), and Python, Node,
                   Rust and Godot apps, each with a real quirk of its stack
scripts/           dev-check, make-fixture, make-stack-fixture, scenarios/, vendor.sh (development only)
tests/             pytest tests; tests/probe/ is a throwaway plugin for checking Claude Code behaviour
.worklog/          the work log kept during the hackathon
```

## Development

Needs: `ruff`, `mypy`, `pytest` (e.g. `uv tool install mypy --with pytest`, `uv tool install ruff`, `uv tool install pytest`), `uv` for the Python 3.8 run, the .NET SDK for the fixture's build tests, and `pip-audit` before merges.

```bash
scripts/dev-check            # ruff, ruff format, mypy --strict, pytest
scripts/dev-check --py38     # the same tests on Python 3.8
scripts/make-fixture         # a fresh Bookshelf repo, prints its path
scripts/make-stack-fixture py   # a fresh Python, Node, Rust or Godot fixture repo (py|node|rust|godot)
scripts/make-demo <folder>   # a fresh Unitly repo, the demo video's project (docs/demo-script.md)
scripts/scenarios/all <out> [model] [effort]   # headless scenario runs on every stack (costs tokens)
./try-plugin <folder>        # Claude in that folder with only this plugin
scripts/vendor.sh            # refill solution/vendor/ from its pinned requirements
./check                      # the hand-in check
```

How it was tested: unit and hook tests in `tests/` (on the system Python and on 3.8), and headless scenario runs on the C# fixture and four other stacks, with three models, with results in [docs/scenario-results.md](docs/scenario-results.md). Known limits found there are written up in [docs/rnd/](docs/rnd/).

The original challenge brief is kept in [docs/hackathon-brief.md](docs/hackathon-brief.md).

## Licence

Apache License 2.0, see [LICENSE](LICENSE). Copyright 2026 Piotr Smolański. The vendored `tomli` in `solution/vendor/` keeps its own MIT licence.
