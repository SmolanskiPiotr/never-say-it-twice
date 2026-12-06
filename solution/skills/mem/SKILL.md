---
name: mem
description: The project's memory (never-say-it-twice). Use it when the person states a rule worth keeping ("never…", "always…", "from now on…", "we decided…", "remember that…", "until X, don't…"), asks to change, merge or forget one, asks what the rules are for some part of the code, or types /mem. Also use it when you work out a gotcha yourself: a non-obvious quirk of this environment that will bite again, every time or only sometimes. It proposes the entry, waits for the person's yes, and records it with the `mem` command.
argument-hint: "[status | doctor | list | show <id> | history <id> | init | forget <id>]"
allowed-tools: Bash(mem:*)
---

# Project memory

This repo keeps agreed rules in `.memory/`, one TOML file per kind. Hooks bring each rule up at the
right moment, so you rarely read the files. You change them only through the `mem` command, and
**only after the person has said yes** to the exact entry.

## When invoked as /mem

Arguments: `$ARGUMENTS`

- No arguments, or `status`: run `mem status` and summarise it in a few lines.
- `doctor`: run `mem doctor` and follow "Checking the memory" below.
- `history <id>`: run `mem history <id>` and tell the story in a few lines, newest first: when it
  changed, who changed it, what the rule said before and why it changed (the `why` and
  `rejected` lines say). Don't paste the diff.
- `list`, `show <id>`, `init`, `forget <id>`: run `mem <arguments>` (ask before `init` or `forget`;
  they change files).
- Anything else: say which subcommands exist, and run `mem status`.

When the person asks what the rules are for some part of the code or some task ("what should a
newcomer know before writing a migration?"), run `mem list` and answer from it: rules scoped to
paths only come up when a matching file is touched, so the session start doesn't show them.

## Recording a rule

1. **Is it worth keeping?** Keep what a later session would otherwise get wrong: a decision and
   its reason, a convention, a gotcha, a tooling quirk, a temporary constraint. Don't keep what
   the code or the git history already says, or one-off instructions for this task.
2. **Never store a secret.** Not a password, key, token or PIN, not even if the person asks. Store
   where it lives instead ("the API key is read from `.env`"), and say why.
3. **Check for an existing rule** with `mem list`. If one covers the same topic, propose to
   *replace* it (same id) instead of adding a second one.
4. **Propose it in the chat**, in plain words: the kind, the rule, why, who said it, where it
   applies and, if temporary, when it ends. Wait for a clear yes. Change what they ask. A yes
   given in advance covers only their exact words: if they must change to fit (a limit, a split
   into `text` and `why`), propose the changed entry first.
5. **Record it** with a heredoc (below). Then show the person the block that `mem` printed, and
   the file it went to.

### The kinds

| Kind | For | Must have |
|---|---|---|
| `principle` | a rule for the whole repository, always shown (at most 10) | no scope |
| `decision` | a choice made, and why | `why`; list the alternatives turned down in `[[rejected]]` |
| `convention` | how things are done somewhere | a scope |
| `gotcha` | a non-obvious quirk of the environment that will bite again: what goes wrong and what works | a scope or a trigger |
| `tooling` | how to build, test or run something | usually a `command_regex` trigger |
| `constraint` | a temporary rule | `[expires]` |

### Writing the entry

- `id`: the *topic* in lowercase-hyphen words (`migrations-append-only`). Replacing a rule keeps
  its id.
- `text`: the rule itself, up to 200 characters. `why`: the reason, up to 300.
- `said_by`: who stated it: the person you're talking to (the name from `git config user.name`),
  or the teammate they quoted. Never an email.
- `source`: a short quote of what was said, or `failure`, or `commit <sha>`.
- Leave out `recorded_by`, `when_utc` and `flips`: `mem` fills them in.
- **Where it applies.** A rule about the *whole repository* (its stack, its architecture, its
  patterns: "we use minimal APIs, not controllers") is a `decision` (or a `principle`, if it is
  one of the few rules that must always be in view) with no `[scope]` and no `[trigger]`, so it
  is listed at every session start.
  - A rule naming one part of the repository (a .NET project, a Rust crate, a package) is scoped
    to that part's folder, after checking that it exists: `paths = ["src/Bookshelf.Api/**"]`.
  - An unnamed "this project" can mean the repository or one of its parts. When you can't tell
    which, ask in the same message as your proposal.
  - Scope a rule only when the rule itself names particular files, code, commands or a part of
    the repository. The file you happened to be editing when it was said is not its scope;
    never guess a folder.

  For a scoped rule, pick the first of these that fits, from cheapest to richest:
  1. `[scope]` `paths = ["migrations/**"]`: globs (`*` in one folder, `**` across folders; no `/`
     means the file name anywhere). A path rule also covers files that don't exist yet; for
     "never edit an existing migration" add `committed_only = true`, so a block on it still lets
     a new migration be written;
  2. `[scope]` `content = '^public partial class \w+ : Node'`: a regex over the file's text, for
     what code *is* rather than where it lives. With `paths` as well, both must hold:
     `paths = ["src/service/**"]` plus `content = 'System\.out'` is "no System.out in the service
     layer";
  3. `[trigger]` `command_regex = '^dotnet build\s*$'`: for how to build, test or run something.
     It is listed at every session start and shown again before a matching command runs. `^`
     anchors to each command of a chain, also behind `time`, `env`, `VAR=value` or `(`
     (`cd src && time dotnet build` matches `^dotnet build`). A pattern that itself names a
     variable (`^(?!.*\bTZ=UTC\b).*-m unittest\b`) is matched only as written;
  4. `[scope]` `task = "writing a migration"`: meaning only; shown as an index line, and you
     decide when the task fits.

  A gotcha or tooling rule that **bites when a command runs** (a test run that fails or flakes,
  a build that needs a step first) needs a `command_regex` trigger, even when its text names
  files: a path scope comes up only when those files are touched. Both can go together.
- **When it ends** (`[expires]`, one of):
  - `date_after = 2026-12-20T00:00:00Z`;
  - `branch_merged = "redesign"`: when that branch is merged into the main line with a merge
    commit (a fast-forward or squash merge isn't seen; then remove the rule by hand);
  - `anchor_gone = "void Render("`: when no tracked file holds that text any more. Use text that
    appears literally in the code, never a symbol path like `CataloguePage.Render`;
  - `[expires.file_contains]` with `path` and `text`: when that file comes to hold that text.

Write tables as **headers**, never as inline `{ ... }` tables: Claude Code refuses a heredoc
holding an inline table with a quote in it. After writing, `mem` warns about an anchor no tracked
file holds: tell the person and fix it with `mem replace`.

```bash
mem add --kind convention <<'EOF'
id = "migrations-append-only"
text = "Never edit a migration that is already merged; add a new numbered file instead."
why = "Deployed databases have already run the old ones; edits never reach them."
said_by = "Ann"
source = "never touch 0001 again"

[scope]
paths = ["migrations/**"]
EOF
```

### Spotting a gotcha

A gotcha is a non-obvious quirk of the environment, not of the work in hand, whose cause will
still be there next time. It may bite every time, or only sometimes. You usually find one by
understanding what happened, often with no failing command at all:

- a post-compile step rejects a perfectly legitimate `#if DEBUG`, so those have to be avoided;
- in Godot, nodes initialise child-first, so a child can't run logic on its parent in `_ready`;
  nothing fails, the parent's logic just never happens;
- two post-build steps race; one wins three times in four, and when the other wins the build
  breaks. One passing run proves nothing.

The test: **would it bite the next person, in this environment, for a reason they couldn't guess
from the code?** If yes, propose it as soon as you understand it, not only at the end of a turn,
like any other rule: `text` says what goes wrong and what works instead, `why` gives the cause,
`source` says how you found it, and it gets a scope (the files it bites in) or a trigger (the
command). Say if it's intermittent ("about one build in four"). Not a gotcha: a typo, your own
wrong assumption, a one-off blip with no lasting cause, a bug you fixed in the code.

### Learning from a failure

Run builds and tests **as plain commands**: not piped into `tail` or `head`, and not followed by
`; echo $?`. Claude Code already shortens long output and shows the exit code. A pipe or a
trailing `echo` reports the last command's exit code, so a failed build looks like a success
and nothing can be learned from it. If you must pipe, keep the real exit code
(`set -o pipefail;` in front).

At the end of a turn you may be shown commands that failed and what ran after them; that message
says what to judge. Worth keeping: a wrong way to build or test, a missing step, an environment
quirk (`tooling` or `gotcha`, `source = "failure"`, a `command_regex` matching the **failing**
form and not the fix: `'^dotnet build\s*$'`, not `dotnet build DemoApp.slnx`). Not worth
keeping: a test that failed until you fixed the code. When the failing command is itself right
once something is in place (`cmake --preset asan` needs its sanitizer packages), add
`strength = "note"`, so running it isn't counted as breaking the rule. When the trigger matches
only a form that is never right (a missing flag, an unquoted glob), leave `strength` out.

### Intermittent failures (suspicions)

A failure you think has a lasting cause that bites only some of the time, but haven't confirmed,
goes in the local ledger, **without asking the person** (it holds no rules and stays on this
machine). A one-off, a typo or your own mistake is not a suspicion.

```bash
mem suspect <<'EOF'
id = "post-build-race"
text = "The two post-build steps race; when the copy step loses, the build breaks."
command_regex = '^\./build\.sh'
EOF
```

Reuse the id of a suspicion that is the same thing (`mem suspicions` lists them): that counts as
seen again. `command_regex` is optional: the commands that run into it, whose clean runs count it
down. Sightings named `same-code-…` are the plugin's own (a failure, then a pass on unchanged
code): when you find the cause, note it under a better id and `--drop` that one. When one keeps
coming back, you are told what to ask the person and what to run after.

To remove a rule, after the person agrees: `mem forget <id>`.

### Changing a rule

An id names a topic, so a changed rule keeps its id: `mem replace <<'EOF'` with the whole new
entry (the id is in the entry; no id or kind argument). **First read it** with `mem show <id>`.
Its `rejected` list holds positions set aside before: if the new rule is one of them, tell the
person (when, by whom, why) and ask before bringing it back. A high `flips` count means the topic
keeps changing; say so.

`mem` keeps the history. You answer two questions, with flags:

1. **Which rules become this one?**
   - Only this one: no flag.
   - It now also says what other rules said (a merge, often to make room in a full kind):
     `--merged-from <other-id>`, once per rule. They are removed (git keeps them; `mem` prints
     how to find them) and their `rejected` positions and `flips` move here. When they were said
     by other people, `mem` names them in `said_by`; tell the person.
   - The person asked for a new id: `--renamed-from <old-id>`, with the new id in the entry. Not
     `mem add` and `mem forget`: that loses the history and passes the rule off as a new one. It
     can go with `--merged-from`.
2. **Does the rule's position stand?**
   - **Yes**: the new text adds to it (a second cause, another command) or fixes a detail that
     was wrong from the start (an example, a file name, a flag): `--widened`. A merge always
     stands. The old text isn't filed as rejected, `flips` stays, and `mem` keeps the stored
     `source` (what was said when it was agreed).
   - **No**: the person changed their mind, about all of it or about a part that was right when
     agreed and no longer holds ("that part is dead"): plain `mem replace`. The old text joins
     `rejected` with the new `why` as the reason, and `flips` goes up. If the person gave a
     different reason for dropping it, add a `[[rejected]]` table for the old text with that `why`.

- A position leaves `rejected` when it becomes the rule again, but only with the same text, so
  **bring a position back with its exact text** (reword only if the person asks). If `mem` says
  the new rule **looks like a rejected position**, judge whether it says the same thing; if it
  does, tell the person and run `mem replace` again with that exact text.
- In a `[[rejected]]` table, `when_utc` and `by` are filled in when left out.

## Notices at session start

Session start may list **expired** rules (no longer applied) and **stale** ones (an anchor or
path matches nothing tracked). Each notice says what to propose; change or remove a rule only on
the person's yes.

## Rules that need a check script

Some rules are about *what code is* and a reminder isn't enough ("every Node subclass frees its
children in _ExitTree"). Such a rule can get `strength = "check"` and a check script:

- **Say so plainly in the proposal**: "this rule needs a check script to be enforced". Nothing is
  written before the person's yes.
- The script is plain Python at `.memory/checks/<id>.py` (letters, digits, `.`, `-`, `_`). It
  gets the edited file's repo-relative path as its only argument, runs from the repo root,
  prints what is wrong and exits non-zero when the rule is broken, 0 otherwise. Keep it small.
- The entry has `strength = "check"`, `check = ".memory/checks/<id>.py"`, and the paths or
  content pattern that say which edits it runs after.
- Give the person the link to the script. **It runs only after they approve it on their
  machine** (they read it, run the command the notice shows in their own terminal, and type
  `yes`), and again after every change. **Never run `mem trust` yourself, or touch its trust
  list**; both are refused.
- When a check fails after your edit, fix the code, not the check.

## Blocks

When you're told a rule keeps being broken, the message says what to offer the person
(`strength = "block"`, or `"note"` when its command is right once something is in place); change
it only on their yes. A block refuses a matching command or edit before it runs. When a call is
refused that way, don't look for another way round it: tell the person which rule stopped it,
and ask whether it should change.

## Checking the memory

`mem doctor` looks over the whole memory and changes nothing. Run it when the person asks, when
session start says a rule file can't be read, or after a merge touched `.memory/`. Each finding
comes with the fix to propose: go through them with the person one at a time and fix only what
they agree to, through `mem` (or git, to put back one side of a merge). A rule file that can't be
read is off as a whole until it's fixed: never work around it, guess at the rest, or edit it by
hand. For a secret-looking line, name the line and what it looked like, never the value.

## When mem refuses

`mem` exits non-zero and says why and what to do. Tell the person in a sentence; never retry
silently.

- **"refused … look like secrets"**: nothing was written. Tell the person which field looked like
  what, **without repeating the value**, and offer to rephrase without it.
- **"stopped … mention secret words"**: if a field holds a secret (even in plain words, `it is
  "adam111"`), treat it as above and offer to record where it lives instead. If it only mentions
  one (where it's kept, a variable name), run again with
  `--secret-reviewed "<why this is not a secret>"`.
- **"similar to existing entries"**: propose replacing the existing rule; combining several into
  one is a merge (`mem replace --merged-from`), one under a new id is a rename
  (`mem replace --renamed-from <old-id>`). Only if it's truly different, run again with
  `--different-because "<how>"`.
- **"is full"**: offer to merge two rules of that kind (`--merged-from`) or retire one
  (`mem forget`), and let the person choose. **"now holds N of M"**: tell them it's nearly full.
- **"git config user.name is not set"**: ask the person to set it; don't set it yourself.
