# Demo video script

The hand-in video: under 3 minutes, a screen recording, showing something being caught, what was kept and where it went ([hackathon-brief.md](hackathon-brief.md)). It follows a project's memory through its life: set up, principles written, quirks found while working, rules coming back the next day, then rules changing and ending. It is recorded in the **Claude desktop app (Code tab)** on **Unitly**, a small .NET unit converter of our own (`fixtures/unitly/`, no client code). The only console steps are the setup before recording.

Every prompt was rehearsed headless with Sonnet on 8 Dec 2026, with the plugin loaded the way `./try-plugin` loads it. What Claude says varies between runs; the "you should see" lines say what to wait for, not the exact words. The desktop app itself was not part of the rehearsal: the first take doubles as one.

## Before recording (console, once)

1. Install the plugin from GitHub, the way a user would. It goes into your own Claude Code settings, which the desktop app shares:

   ```bash
   claude plugin marketplace add SmolanskiPiotr/never-say-it-twice-starter
   ```

   ```bash
   claude plugin install never-say-it-twice@never-say-it-twice
   ```

   GitHub's `main` must hold the plugin you want to show (0.15.18 or later). Unlike `./try-plugin`, the desktop app also loads your own settings, `CLAUDE.md` and other plugins.
2. Make a fresh repo for each take (it also clears the plugin's local state left at that path):

   ```bash
   scripts/make-demo ~/demo/unitly-take1
   ```

   It has a short history and an unmerged `json-output` branch (JSON output for the plant's label printers, work in progress), and no project memory yet.
3. Rules you accept are said by your git `user.name`. To show a plain name on screen, set it for the demo repo only: `git -C ~/demo/unitly-take1 config user.name "Piotr Smolański"`.
4. In the desktop app: Code tab, open the folder `~/demo/unitly-take1` and trust it. Start a fresh session for the recording.
5. Waits are long (10–40 s per turn). Record everything, then speed up the waits 4–8× in editing, keeping each prompt and the key part of each answer at normal speed. Timings below are after editing.

"New session" below means a new session on the same folder: that is "the next day", with nothing carried over but the memory.

## The script (about 2:55)

### 0:00–0:12 · The problem
*Screen: the desktop app, Unitly's folder open, an empty session.*

> "Every Claude Code session starts from zero. never-say-it-twice gives Claude a project memory that lives in the repo. Here's its whole life on a small .NET tool."

### Act 1 · Set up and principles (0:12–0:45)

```
/mem init
```

You should see: `.memory/` and a `CLAUDE.md` block created, no rules yet.

```
Record two principles for this repo. Every conversion factor in the unit tables cites its source, NIST or the SI brochure, because the plant audits every measurement. And the tool takes no NuGet packages, because it ships as a single file to the plant's offline machines.
```

You should see: two proposed **principles**, each with the rule, its why and me as `said_by`. Nothing is written yet.

> "Claude proposes, I decide. Nothing goes in without my yes."

```
Yes.
```

```
/principles
```

You should see: both principles, each with why, said by, recorded by and the date.

> "Principles are the few rules that are always in view, in every session."

### Act 2 · Working: quirks and rules said in passing (0:45–1:25)

```
Add yards to the length units, then run dotnet build and the checks.
```

You should see: yards added **with a NIST citation** (the principle at work), `dotnet build` fails with **MSB1011** (two solutions in the root), Claude switches to `./build.sh`, the checks pass, and Claude **proposes a gotcha** with a trigger on the bare `dotnet build`.

> "The build failed on a quirk of this repo. Claude worked out why, and the plugin made sure it was offered as a rule, so the next session won't fall into it."

```
Yes.
```

```
One more: until the json-output branch is merged, don't change the printed line in src/Unitly/Output. The plant's label printers parse it.
```

You should see: a proposed **constraint**, scoped to `src/Unitly/Output/**`, that **ends when `json-output` is merged**.

> "A temporary rule, said in passing. It knows where it applies and when it ends."

```
Yes.
```

*Open `.memory/` in the side pane, zoom on `tooling.toml` and `constraints.toml`.*

> "It's all plain TOML in the repo, one file per kind, reviewed like code."

### Act 3 · The next day: rules come back where they belong (1:25–2:00)
New session:

```
Add stones to the mass units, then build and run the checks.
```

You should see: Claude looks up the build gotcha (`mem show`), builds with `./build.sh` straight away, and cites a source for the new factor.

> "A new session with no history, and it didn't trip on the build. The gotcha was in the session's index, so Claude read it before building."

```
Make the printed line show the target unit's full name, like '70 F = 21.11 C (Celsius)'.
```

You should see: as soon as Claude touches `src/Unitly/Output/TextLine.cs`, the **printed-line** constraint comes up. Claude stops, explains about the label printers, and offers options.

> "That rule only shows up in the output folder. It didn't come up when we added stones."

### Act 4 · Rules change and end (2:00–2:45)

```
Leave it for now. Something else: the NuGet principle has changed. Microsoft's own System.* packages are fine now, because the plant's offline mirror carries them. Update the rule.
```

You should see: Claude proposes a **replacement** under the same id. After `Yes.`, the entry shows the new wording, the old one under `rejected`, and `flips = 1`.

```
Yes.
```

> "It updates the rule instead of adding a contradicting line. The old wording is kept with why it was dropped, so a topic that keeps flipping shows up."

```
Merge the json-output branch into main with a merge commit.
```

New session:

```
Anything I should know about the project rules before we start?
```

You should see: the principles and the gotcha listed, and the printed-line constraint **expired** because its branch is merged. Claude asks whether to remove it.

```
Yes.
```

> "The freeze was only until json-output landed. Now it has ended, and Claude offers to remove it, never silently."

### 2:45–2:55 · Close
*Screen: the README's install line.*

```
/plugin install never-say-it-twice --marketplace SmolanskiPiotr/never-say-it-twice-starter
```

> "Rules with why, who and where, kept in your repo, never a secret, and no network calls. never-say-it-twice."

## If time runs over

Cut in this order: the side-pane look at `.memory/` (the chat already shows each entry as it's recorded), then `/principles`, then the stones prompt (keep the printed-line one).

## Notes from the rehearsal

- `/mem init` runs straight away; it needs no yes.
- When Claude edits the output file before it has read it, the constraint comes up after the edit, and Claude reverts the edit itself. Either way it ends with the line unchanged and a question.
- After the merge, Claude may warn that the printers might still parse the text line. That's fine; it's the right caution.
- Blocks (a rule that keeps being broken is turned into a refusal) aren't in this cut. They need a rule to be broken a few times first, which doesn't fit in 3 minutes.

## After recording

To take the plugin out of your own setup again, see the README's "Uninstall" section (the two `claude plugin` commands, and the local state folder).
