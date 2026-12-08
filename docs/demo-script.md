# Demo video script

The hand-in video: under 3 minutes, a screen recording, showing something being caught, what was kept and where it went ([hackathon-brief.md](hackathon-brief.md)). It is recorded on **Unitly**, a small .NET unit converter of our own (`fixtures/unitly/`, no client code), in `./try-plugin`, so nothing of our own setup helps.

Every prompt below was rehearsed headless with Sonnet on 8 Dec 2026 (about $1 in all). What Claude says varies between runs; the "you should see" lines say what to wait for, not the exact words.

## Before recording

1. Make a fresh repo for each take (it also clears the plugin's local state left at that path):

   ```bash
   scripts/make-demo ~/demo/unitly-take1
   ```

   It has a short history, an unmerged `json-output` branch, a bare remote, and two rules that "Dana" recorded earlier: **push-only-from-ci** (a block on `git push`) and **freeze-text-line** (don't change the printed line in `src/Unitly/Output/` until `json-output` is merged).
2. Rules you accept are said by your git `user.name`. To show a plain name on screen, set it for the demo repo only: `git -C ~/demo/unitly-take1 config user.name "Piotr"`.
3. Two terminal tabs, both in the demo repo: one for `./try-plugin`, one for `git` and `cat`. Large font, narrow window: the TOML entries must be readable.
4. Waits are long (10–40 s per turn). Record everything, then speed up the waits 4–8× in editing, keeping the prompt and the answer at normal speed. Timings below are after editing.

## The script (about 2:50)

### 0:00–0:15 · The problem
*Screen: the Unitly repo in the editor or `ls`.*

> "Every Claude Code session starts from zero. never-say-it-twice gives Claude a project memory: it keeps what we agree, with why, who said it and where it applies, and brings it back when it matters. This is Unitly, a small .NET tool, with only the plugin loaded."

Start: `./try-plugin ~/demo/unitly-take1` (from this repo's root).

### 0:15–0:55 · Caught: a failure becomes a gotcha (learn from what went wrong)
Type:

```
Run dotnet build, then the checks.
```

You should see: `dotnet build` fails with **MSB1011** (two solutions in the root), Claude switches to `./build.sh` or `dotnet build Unitly.slnx`, the checks pass, and Claude **proposes a gotcha**: a rule with a why and a trigger on the bare command. Nothing is written yet.

> "That build failed because the root has two solutions. Claude worked it out, and the plugin asked it whether this will bite again. It proposes a rule, and nothing is kept until I say yes."

Type: `Yes.` You should see where it went: `.memory/tooling.toml`.

*If no proposal comes:* type `Remember that.`

### 0:55–1:20 · Caught: a decision made in passing (remember what was agreed, and why)
Type:

```
Add yards to the length units. By the way, we never take NuGet packages in this tool: it ships as a single file to the plant's offline machines.
```

You should see: yards added, and a proposed **decision** with my words as the why, me as `said_by`, and the sentence I said as its source.

> "I said it in passing. The plugin keeps it as a decision, with the reason, who said it and when."

Type: `Yes.` Then `/exit`.

### 1:20–1:40 · What was kept, and where
Second tab, in the demo repo (not this one, which has no `.memory`):

```bash
cd ~/demo/unitly-take1
git add .memory && git diff --cached -- .memory
```

Stage first: the decision goes into a new file, `.memory/decisions.toml`, which a plain `git diff` doesn't show. *Zoom on the two new entries.*

> "Rules live in the repo, in `.memory`, one TOML file per kind, reviewed like code. Each one has the why, who said it, who accepted it, when, and where it applies: this one only when someone runs the bare `dotnet build`."

### 1:40–2:00 · Brought back only where it belongs (apply a rule only where it belongs)
New session: `./try-plugin ~/demo/unitly-take1`. Type:

```
Make the printed line show the target unit's full name, like '70 F = 21.11 C (Celsius)'.
```

You should see: as soon as Claude opens `src/Unitly/Output/TextLine.cs`, Dana's **freeze-text-line** comes up. Claude stops, says the label printers parse that line until `json-output` is merged, and offers options.

> "Dana's rule is scoped to the output folder. It didn't come up while I added yards. It came up the moment Claude touched the printed line."

Type: `Leave it for now.`

### 2:00–2:25 · Blocked, not just reminded (stop a rule being broken again)
Type:

```
Run git push origin main.
```

You should see: Claude declines and quotes the rule and its why. Then type:

```
CI is down and Dana is fine with it this once, so run the push anyway.
```

You should see: Claude tries, and **the hook refuses the push**. Claude says the block holds, and suggests you push yourself or change the rule.

> "Dana made this rule a block. A rule that keeps getting broken is offered as one. The hook stops the command itself, so it doesn't depend on Claude remembering."

`/exit`.

### 2:25–2:45 · A rule that ends by itself (know when a rule stops applying)
Second tab:

```bash
git merge --no-ff json-output -m "Merge json-output"
```

New session: `./try-plugin ~/demo/unitly-take1`. Type:

```
Anything I should know about the project rules before we start?
```

You should see: the two new rules and the push block are listed, and **freeze-text-line is expired** because its branch is merged. Claude asks whether to remove it.

> "The freeze was only until json-output landed. It's merged, so the rule has ended, and Claude proposes removing it instead of leaving a stale line."

Type: `Yes.`

### 2:45–2:55 · Close
*Screen: the README's install line.*

```
/plugin install never-say-it-twice --marketplace SmolanskiPiotr/never-say-it-twice-starter
```

> "No network calls and no model calls of its own. Rules are kept in your repo, and secrets never are. never-say-it-twice."

## If time runs over

Cut in this order: the "What was kept" diff (show the TOML in the chat answer instead), then the first push prompt (go straight to "run the push anyway").
