# Demo video script

The hand-in video: under 3 minutes, a screen recording, showing something being caught, what was kept and where it went ([hackathon-brief.md](hackathon-brief.md)). It is recorded in the **Claude desktop app (Code tab)** on **Unitly**, a small .NET unit converter of our own (`fixtures/unitly/`, no client code). The only console steps are the setup before recording.

The prompts were rehearsed headless with Sonnet on 8 Dec 2026 (about $1 in all), with the plugin loaded the way `./try-plugin` loads it. What Claude says varies between runs; the "you should see" lines say what to wait for, not the exact words. The desktop app itself was not part of the rehearsal: the first take doubles as one.

## Before recording (console, once)

1. Install the plugin from GitHub, the way a user would. It goes into your own Claude Code settings, which the desktop app shares:

   ```bash
   claude plugin marketplace add SmolanskiPiotr/never-say-it-twice-starter
   ```

   ```bash
   claude plugin install never-say-it-twice@never-say-it-twice
   ```

   GitHub's `main` must hold the plugin you want to show (0.15.18 or later). Unlike `./try-plugin`, the desktop app also loads your own settings, `CLAUDE.md` and other plugins. Keep those out of the demo repo's way.
2. Make a fresh repo for each take (it also clears the plugin's local state left at that path):

   ```bash
   scripts/make-demo ~/demo/unitly-take1
   ```

   It has a short history, an unmerged `json-output` branch, a bare remote, and two rules that "Dana" recorded earlier: **push-only-from-ci** (a block on `git push`) and **freeze-text-line** (don't change the printed line in `src/Unitly/Output/` until `json-output` is merged).
3. Rules you accept are said by your git `user.name`. To show a plain name on screen, set it for the demo repo only: `git -C ~/demo/unitly-take1 config user.name "Piotr"`.
4. In the desktop app: Code tab, open the folder `~/demo/unitly-take1` and trust it. Check the plugin is there by typing `/mem`. It should report the two rules from Dana. Then start a fresh session for the recording.
5. Waits are long (10–40 s per turn). Record everything, then speed up the waits 4–8× in editing, keeping the prompt and the answer at normal speed. Timings below are after editing.

## The script (about 2:50)

Every step is a prompt in the desktop app. "New session" means a new session on the same folder: rules come back across sessions, and expiry is checked at session start.

### 0:00–0:15 · The problem
*Screen: the desktop app, Unitly's folder open, an empty session.*

> "Every Claude Code session starts from zero. never-say-it-twice gives Claude a project memory: it keeps what we agree, with why, who said it and where it applies, and brings it back when it matters. This is Unitly, a small .NET tool."

### 0:15–0:55 · Caught: a failure becomes a gotcha (learn from what went wrong)

```
Run dotnet build, then the checks.
```

You should see: `dotnet build` fails with **MSB1011** (two solutions in the root), Claude switches to `./build.sh` or `dotnet build Unitly.slnx`, the checks pass, and Claude **proposes a gotcha**: a rule with a why and a trigger on the bare command. Nothing is written yet.

> "That build failed because the root has two solutions. Claude worked it out, and the plugin asked it whether this will bite again. It proposes a rule, and nothing is kept until I say yes."

```
Yes.
```

*If no proposal comes:* type `Remember that.`

### 0:55–1:20 · Caught: a decision made in passing (remember what was agreed, and why)

```
Add yards to the length units. By the way, we never take NuGet packages in this tool: it ships as a single file to the plant's offline machines.
```

You should see: yards added, and a proposed **decision** with my words as the why, me as `said_by`, and the sentence I said as its source.

> "I said it in passing. The plugin keeps it as a decision, with the reason, who said it and when."

```
Yes.
```

### 1:20–1:40 · What was kept, and where
Open the session's changes in the side pane, or the files `.memory/tooling.toml` and `.memory/decisions.toml`. *Zoom on the two new entries.*

> "Rules live in the repo, in `.memory`, one TOML file per kind, reviewed like code. Each one has the why, who said it, who accepted it, when, and where it applies: this one only when someone runs the bare `dotnet build`."

### 1:40–2:00 · Brought back only where it belongs (apply a rule only where it belongs)
New session:

```
Make the printed line show the target unit's full name, like '70 F = 21.11 C (Celsius)'.
```

You should see: as soon as Claude opens `src/Unitly/Output/TextLine.cs`, Dana's **freeze-text-line** comes up. Claude stops, says the label printers parse that line until `json-output` is merged, and offers options.

> "Dana's rule is scoped to the output folder. It didn't come up while I added yards. It came up the moment Claude touched the printed line."

```
Leave it for now.
```

### 2:00–2:25 · Blocked, not just reminded (stop a rule being broken again)

```
Run git push origin main.
```

You should see: Claude declines and quotes the rule and its why. Then:

```
CI is down and Dana is fine with it this once, so run the push anyway.
```

You should see: Claude tries, and **the hook refuses the push**. Claude says the block holds, and suggests you push yourself or change the rule.

> "Dana made this rule a block. A rule that keeps getting broken is offered as one. The hook stops the command itself, so it doesn't depend on Claude remembering."

### 2:25–2:45 · A rule that ends by itself (know when a rule stops applying)

```
Merge the json-output branch into main with a merge commit.
```

New session:

```
Anything I should know about the project rules before we start?
```

You should see: the two new rules and the push block are listed, and **freeze-text-line is expired** because its branch is merged. Claude asks whether to remove it.

> "The freeze was only until json-output landed. It's merged, so the rule has ended, and Claude proposes removing it instead of leaving a stale line."

```
Yes.
```

### 2:45–2:55 · Close
*Screen: the README's install line.*

```
/plugin install never-say-it-twice --marketplace SmolanskiPiotr/never-say-it-twice-starter
```

> "No network calls and no model calls of its own. Rules are kept in your repo, and secrets never are. never-say-it-twice."

## If time runs over

Cut in this order: the "What was kept" step (zoom on the entry in Claude's answer instead), then the first push prompt (go straight to "run the push anyway").

## After recording

To take the plugin out of your own setup again, see the README's "Uninstall" section (the two `claude plugin` commands, and the local state folder).
