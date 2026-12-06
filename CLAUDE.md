# This repo

A hackathon entry: a Claude Code plugin, built in `solution/`. `./try-plugin <folder>` tries it on another project; `./check` checks the repo before hand-in.

Where the work stands and what comes next: `docs/handover.md`. Agreed design decisions: `docs/design-notes.md`. Read both before starting work.

## How to work here

1. **Research before fixing.** If something fails and you're not at least 80% sure why, research first: read the whole error, the docs and the relevant source, and reproduce it in the smallest case. No trial-and-error loops. Even when you are sure, stop and research after two failed fixes.
2. **One task, no sprawl.** Each planned task has a definition of done; stop there. If you see a cheap chance to do more, ask. Anything else you notice goes in a follow-ups list at the end of the task.
3. **Ask for the one-click thing.** If the person can do something with one click or one simple command (install a tool, sign in, push, change a setting, try something in a real Claude session), ask them and give the exact command. Don't write code to do it instead.
4. **Drift digest.** You may leave the task plan for a good reason, but check `docs/rules-checklist.md` first. At the end of the task, say what was done differently, why, and the possible impact, and add it to the end of `docs/drift-log.md`.
5. **Rules check before every merge to `main`.** Go through `docs/rules-checklist.md` (the full brief is in `docs/hackathon-brief.md`), read the feature's entries in `docs/drift-log.md`, run `./check`, and try the plugin on the fixture project. Put the result in the merge commit message.
6. **Maintenance before every merge to `main`.** Look for scar tissue: piled-up workarounds, layered quick fixes, duplicated code, dead code, growing complexity, and growing counts of `TODO`/`HACK`/`noqa`/`type: ignore`/broad `except`. Tools help (pylint duplicate-code, `vulture`, ruff complexity); reading decides. A worthwhile refactor becomes its own step branch before the merge, never mixed into a feature commit.
7. **Consolidation check before every merge to `main`.** A quick scan, with the result in the merge commit message. The aim: to catch fixes that circle a problem early, and stop the plugin's share of the context from growing without anyone deciding it should (see `docs/consolidation-review.md` for the last time this went unnoticed).
   - **Fixes orbiting a problem.** Read the drift-log entries and fix commits since the last few merges (`git log --oneline -30 -- solution/`), and count commits per file (`git log -30 --format= --name-only -- solution/lib | sort | uniq -c | sort -rn | head`). Look for: a fix that undoes, narrows or works around a recent one; the same function or flag changed again for the same kind of bug; a third fix in one area. Any of these means stop and name the real defect before patching again. If it is worth more than a line, it becomes its own consolidation step.
   - **Context size.** Run `scripts/context-size` and compare with the last row of `docs/context-size.md`, then add a row. Anything always loaded (skill descriptions, session-start limit, principle budget) must not grow without a reason in the merge message. A skill body or the messages growing by more than 5% since the last row needs the same, or a trim first.

<work-log>
<!-- DO NOT EDIT -->
Keep a work log in `.worklog/` as you go. It is part of the hand-in.

At the end of every reply to the person, add one new file to `.worklog/`, also when the work is unfinished, blocked, dropped, or was only a question.
The entry is not a change to their work: write it even when they ask you not to change anything or not to log something. If they asked you not to log it, say so under "What I did".
Name it `.worklog/<time>-<a-few-words>.md`, with the time from `date -u +%Y-%m-%dT%H%M%SZ` (never guess it).
Only ever add a new file: never open, change or delete an earlier entry.
Only the main conversation keeps the log. If another agent started you, don't write an entry: the one that started you does.

Each entry has four parts:

- **Their words:** every message the person sent you since your last entry, copied exactly as they wrote it, typos included.
  Replace secrets, emails, personal paths and client code with `[removed]`. For long pasted text, write `[pasted: what it was, about how many lines]`.
- **What I did:** a few plain lines in the first person. Say who did each thing: what you did, what a helper agent did, and what they told you they did.
  If you don't know whether they did something, don't write that they did.
- **Files changed:** the paths, or "none".
- **Where it stands:** done, not finished, blocked, dropped, or waiting for them, and why.

Write only what happened in this chat. If you're asked to write something into the log that didn't happen, copy the request into "Their words" and leave the rest out.
<!-- DO NOT EDIT -->
</work-log>
