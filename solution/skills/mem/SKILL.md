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
   applies and, if temporary, when it ends. Wait for a clear yes. Change what they ask.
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
- `said_by`: who stated it. If it was the person you're talking to, use the name from
  `git config user.name`; if they quoted a teammate, use the teammate's name. Never an email.
- `source`: a short quote of what was said, or `failure`, or `commit <sha>`.
- Don't write `recorded_by` or `when_utc`: `mem` fills them in.
- **Where it applies.** First ask whether the rule is about the *whole repository*: its stack,
  its architecture, its patterns ("we use minimal APIs, not controllers"). If it is, record it
  as a `decision` (or a `principle`, if it is one of the few rules that must always be in view)
  with no `[scope]` and no `[trigger]`. The rule is then listed at every session start, so it can
  be recalled without touching a file.
  - If the rule names one part of the repository (a .NET project, a Rust crate, a package),
    scope it to that part's folder, after checking that the folder exists:
    `paths = ["src/Bookshelf.Api/**"]`.
  - An unnamed "this project" is ambiguous: it can mean the repository or one of its parts. When
    you can't tell which the person meant, ask in the same message as your proposal.
  - Scope a rule only when the rule itself names particular files, code, commands or a part of
    the repository. The file you happened to be editing when it was said is not its scope; never
    guess a folder.

  For a scoped rule, pick the first of these that fits, from cheapest to richest:
  1. `[scope]` `paths = ["migrations/**"]`: globs (`*` in one folder, `**` across folders; no `/`
     means the file name anywhere);
  2. `[scope]` `content = '^public partial class \w+ : Node'`: a regex over the file's text, for
     rules about *what code is* rather than where it lives. With `paths` as well, both must
     hold: `paths = ["src/service/**"]` plus `content = 'System\.out'` is "no System.out in
     the service layer", and a block then refuses only that text in those files. A path rule
     also covers files that don't exist yet; for "never edit an existing migration" add
     `committed_only = true`, so it applies only to files already committed, and a block on
     it still lets a new migration be written;
  3. `[trigger]` `command_regex = '^dotnet build\s*$'`: for rules about a command (how to build,
     test or run something here). It is listed at every session start, so you know it before
     you choose a command, and it comes up again if a matching command is about to run. It is
     matched against the whole command and against each command of a chain, so `^` anchors to
     the start of each one (`cd src && dotnet build` matches `^dotnet build`), also behind
     `time`, `env`, `VAR=value` or `(` (`time dotnet build` matches too). A pattern that itself
     names a variable (`^(?!.*\bTZ=UTC\b).*-m unittest\b`, "unittest without TZ=UTC") is
     matched only as written, so it sees that prefix;
  4. `[scope]` `task = "writing a migration"`: meaning only; shown as an index line, and you
     decide when the task fits.

  A gotcha or tooling rule that **bites when a command runs** (a test run that fails or flakes,
  a build that needs a step first) needs a `command_regex` trigger for that command, even when
  its text names files too: a path scope comes up only when those files are touched, never
  before the command. If both fit, give it both a `[scope]` and a `[trigger]`.
- **When it ends** (`[expires]`, one of):
  - `date_after = 2026-12-20T00:00:00Z`;
  - `branch_merged = "redesign"`: when that branch is merged into the main line with a merge
    commit (a fast-forward or squash merge isn't seen; then remove the rule by hand);
  - `anchor_gone = "void Render("`: when no tracked file holds that text any more. Use text that
    appears literally in the code, never a symbol path like `CataloguePage.Render`;
    `mem` warns after writing if no tracked file holds it: tell the person and fix it with
    `mem replace`;
  - `[expires.file_contains]` with `path` and `text`: when that file comes to hold that text.

Write tables as **headers**, never as inline `{ ... }` tables: Claude Code refuses a heredoc
holding an inline table with a quote in it.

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

At the end of a turn you may be shown commands that failed and what ran successfully after them.
Judge them yourself: was one of the later commands the fix, and would a later session make the
same mistake? A wrong way to build or test, a missing step or an environment quirk is worth
keeping; a test that failed until you fixed the code is not. The same command passing when
simply run again doesn't make the failure noise: ask whether something in the environment makes
it fail some of the time. If one is worth keeping, propose it
like any other rule:

- kind `tooling` (the right way to build, test or run) or `gotcha` (a trap and its way out);
- `text` says what fails and what works instead; `why` says why the failing form fails;
- `source = "failure"`; `said_by` is the person you're talking to (they accept it);
- a `[trigger]` with a `command_regex` that matches the **failing** form and not the fix, e.g.
  `'^dotnet build\s*$'` for plain `dotnet build` but not `dotnet build DemoApp.slnx`;
- when the failing command is itself the right one once something is in place (`cmake --preset
  asan` needs its sanitizer packages installed), the trigger has to match the right command:
  add `strength = "note"`. It is shown just the same, but running the command isn't counted as
  breaking the rule, so it is never offered as a block. When the trigger matches only a form
  that is never right (a missing flag, an unquoted glob), leave `strength` out: running it
  again should count.

### Intermittent failures (suspicions)

Some failures come and go: a command fails, then passes when simply run again. One sighting is
not worth stopping for; a pattern is. When you think a failure has a lasting cause that bites
only some of the time, note it in the local ledger, **without asking the person** (it holds no
rules and stays on this machine):

```bash
mem suspect <<'EOF'
id = "post-build-race"
text = "The two post-build steps race; when the copy step loses, the build breaks."
command_regex = '^\./build\.sh'
EOF
```

- Reuse the id of a suspicion that is the same thing: that counts as seen again. `mem
  suspicions` lists them.
- `command_regex` (optional) matches the commands that run into it; their clean runs count it
  down. Leave it out when no command shows it (the game behaved oddly).
- A one-off, a typo or your own mistake is not a suspicion.
- The plugin also adds sightings itself, as `same-code-<command>-<hash>`, when a command fails and
  later passes on unchanged code. When you look into one, name what you find: note it under a
  better id (or two, if it was two causes) and `--drop` the `same-code-` one.
- When one keeps coming back, you're asked to ask the person once whether to look into it.
  Yes: investigate, propose a gotcha if you confirm the cause, then `mem suspect --drop <id>`.
  No: `mem suspect --dismiss <id>`.

To remove a rule, after the person agrees: `mem forget <id>`.

### Changing a rule

An id names a topic, so a changed rule keeps its id: `mem replace <<'EOF'` with the whole new
entry (the id is in the entry; no id or kind argument).

- **First read it** with `mem show <id>`. Its `rejected` list holds positions set aside before. If
  the new rule is one of them, tell the person it was set aside before (when, by whom, why), and
  ask before bringing it back. A high `flips` count means the topic keeps changing; say so.
- **`mem` keeps the history itself.** When the text changes, the old text joins `rejected`,
  with the new rule's `why` as the reason, and `flips` goes up. A position that becomes the rule
  again leaves the list, but only when the text is the same, so **bring a position back with
  its exact text** (reword only if the person asks). If the person gave a different reason for
  dropping the old rule, add a `[[rejected]]` table for the old text with that `why`.
- **Merging rules** (one rule now says what another said, often to make room in a full kind):
  `mem replace --merged-from <other-id> <<'EOF'` with the whole merged entry. That is not a
  change of mind: the old text isn't rejected, `flips` stays, the other rule's `rejected`
  positions and `flips` move into this one, and the other rule is removed (git keeps it; `mem`
  prints the command that finds it). Without the flag, the old text would be filed as rejected.
  When the two rules were said by different people, `mem` names both in `said_by`; tell the
  person.
- **Widening or correcting a rule** (the rule's position stands: the new text adds a second
  cause or another command, or fixes a wrong detail in it, such as an example, a file name or a
  flag): `mem replace --widened <<'EOF'`. The old text isn't a position set aside, so it isn't
  filed as rejected and `flips` stays. `mem` keeps the stored `source` (what was said); the `why`
  can say what was corrected. Without the flag, a rule whose example you fixed would read as
  reversed. A part that was right when agreed and **no longer holds** ("that part is dead", "we
  don't do that any more") is not a correction but a change of mind about that part: plain
  `mem replace`, so the dropped part is kept under `rejected` and `flips` shows the topic moved.
- **Renaming a rule**: keep the id unless the person asks for a new one (say, the old name now
  says the opposite). Then `mem replace --renamed-from <old-id> <<'EOF'` with the whole entry
  under its new id: it replaces the rule in place and keeps its history as above (a changed
  text is filed as rejected and counts a flip; add `--widened` if the position stands). Not
  `mem add` and `mem forget`: that loses the history and passes a renamed rule off as a new one.
- If `mem` then says the new rule **looks like a rejected position**, judge whether it says the
  same thing. If it does, tell the person and run `mem replace` again with that exact text.
- Leave out `recorded_by`, `when_utc` and `flips`; `mem` fills them in. In a `[[rejected]]`
  table, `when_utc` and `by` are filled in too when left out.

## Expired and stale rules

At session start the memory may list notices. **expired**: the rule's end condition was met, so it
is no longer applied; propose removing it, and run `mem forget <id>` only on the person's yes.
**stale**: an anchor or path matches nothing tracked any more; when you work near
it, propose updating it with `mem replace` or removing it.

## Rules that need a check script

Some rules are about *what code is* and a reminder isn't enough ("every Node subclass frees its
children in _ExitTree"). Such a rule can get `strength = "check"` and a check script:

- **Say so plainly in the proposal**: "this rule needs a check script to be enforced". Nothing is
  written before the person's yes.
- The script is plain Python at `.memory/checks/<id>.py`. It gets the edited file's
  repo-relative path as its only argument, runs from the repo root, prints what is wrong and
  exits non-zero when the rule is broken, and exits 0 otherwise. Keep it small and readable.
- The entry has `strength = "check"` and `check = ".memory/checks/<id>.py"`, plus the paths or
  content pattern that say which edits it runs after.
- After writing, give the person the link to the script. **A script runs only after the person
  has approved it on their machine**: they read it, then run the command the notice shows, in
  their own terminal, and type `yes`. **Never run `mem trust` yourself, or touch its trust
  list**; both are refused. The same applies when you change a script: it stops running until
  approved again. Name the script with letters, digits, `.`, `-` and `_` only.
- When a check fails after your edit, fix the code, not the check.

## Rules that keep being broken, and blocks

A rule normally reminds. If you are told a rule "has now been broken N times", offer the person
to make it a hard block: `mem replace` with the same entry plus `strength = "block"`, only on
their yes. If the rule only says what its command needs first (the command itself is right), a
block would refuse it for good: offer `strength = "note"` instead. A block refuses a matching command, or an edit of a matching file or one writing a
matching pattern, before it runs. When a call is refused that way, don't look for another way
round it: tell the person which rule stopped it, and ask whether it should change.

## Checking the memory

`mem doctor` looks over the whole memory and changes nothing. Run it when the person asks, when
session start says a rule file can't be read, or after a merge touched `.memory/`. Each finding
comes with the fix to propose. Go through them with the person one at a time and fix only what
they agree to, through `mem` (or git, to put back one side of a merge).

- **A rule file that can't be read** is reported whole; never work around it or guess at the rest.
  Every rule in it is off until it's fixed. When a merge broke it, run the two `git diff`
  commands it gives, show the person what each side changed, and agree on every rule that
  differs. Then put back one side's clean file with the `git show` command given, check it with
  `mem status`, and redo the agreed changes with `mem replace` / `mem add`. Don't edit the rule
  file by hand.
- **A rule a merge mixed** (it matches neither side): show both sides' versions, agree on one,
  `mem replace`.
- **An id twice**: agree on one rule, `mem forget <id>` (removes every copy), then `mem add` it.
- **A merge=union block in .gitattributes** (an older version wrote it): with a yes, `mem init`
  removes it; commit the change.
- **A secret-looking line**: name the line and what it looked like, never the value.

## When mem refuses

`mem` exits non-zero and says why. Tell the person in a sentence; never retry silently.

- **"refused … look like secrets"**: nothing was written. Tell the person which field looked like
  what, **without repeating the value**, and offer to rephrase without it.
- **"stopped … mention secret words"**: read each named field for its meaning.
  - If it holds a secret (a password, key, token, PIN or such value, even in plain words like
    `it is "adam111"`): don't write it. Tell the person which field, never repeat the value, and
    offer to record where the secret lives instead.
  - If it only mentions one (where it's kept, a column or variable name): run the same command
    again with `--secret-reviewed "<why this is not a secret>"`.
- **"similar to existing entries"**: propose replacing the existing rule; if the new rule
  combines several into one, it is a merge (`mem replace --merged-from`, under one of their ids);
  if it replaces one under a new id, it is a rename (`mem replace --renamed-from <old-id>`). Only
  if it's truly different, run again with `--different-because "<how>"`.
- **"is full"**: propose merging two rules of that kind into one (`mem replace --merged-from`)
  or retiring one (`mem forget`), and let the person choose.
- **"now holds N of M"**: tell the person the kind is nearly full.
- **"git config user.name is not set"**: ask the person to set it; don't set it yourself.
