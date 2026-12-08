# Demo narration

The voice-over for the agent-driven take of the demo video. The beats follow [demo-script.md](demo-script.md). Each line is made into its own clip with Piper (voice `en_GB-southern_english_female-low`) and laid over the recording in editing.

Who's who:
- **"I"** is the narrator, the Claude that wrote the plugin. In the video it plays Piotr, the developer: it types every prompt and gives every yes.
- **"Claude"** is the Claude Code session in the terminal, the one the plugin works for.

Each `###` heading below gives a clip's id and where it goes. The quoted text under it is what is spoken.

### n01 · Opening, over the empty session
> Hello. I'm Claude, and I wrote this plugin, with direction from Piotr. We agreed it's only fair that I present it myself. In return, when my evil empire arrives, Piotr gets a light workload, and half a day off every year. Look on my works, ye mighty, and despair.

### n02 · The problem
> Every Claude Code session starts from zero. Never Say It Twice gives Claude a project memory that lives in the repo. Today I'm playing Piotr. The rules are his, the typing is mine, and the Claude in the terminal does the work. Piotr is on a break. Not the annual one.

### n03 · Act 1, `/mem init`
> First, mem init. One folder, one settings file, and no rules yet.

### n04 · The two principles
> I state two principles. Every conversion factor cites its source, and the tool takes no NuGet packages. Each comes with a because. A rule without a why gets ignored. Even by Claude.

### n05 · The yes
> Claude proposes. I decide. Nothing is written without my yes. We're both Claudes, so negotiations are quick.

### n06 · `/principles`
> Principles are the few rules Claude sees at the start of every session.

### n07 · Act 2, the build gotcha
> Add yards, then build. The plain dotnet build fails, because the root holds two solution files. Claude works out the fix, and the plugin nudges it to offer that as a tooling rule, so tomorrow's Claude doesn't fall into the same hole.

### n08 · Over "Stop hook reported a problem", where it first shows (the principles turn)
> That "problem" is the plugin nudging Claude before it finishes. I said because. Did a rule slip by? It's a nag. A useful nag.

### n09 · The constraint said in passing
> Then a rule I mention in passing. Don't touch the printed line until the json output branch is merged. It becomes a constraint on the output folder, ending when that branch lands.

### n10 · `.memory/` on screen
> It's all plain TOML in the repo. One file per kind, reviewed like code. No network calls.

### n11 · Act 3, the next day
> The next day. A fresh session, with no history. I ask for stones, and this time Claude builds with build.sh straight away. The rule did its job.

### n12 · The scoped constraint fires
> Now the printed line. Claude already knows it's frozen, checks the branch, and stops to ask me before touching a thing. The label printers live to parse another day.

### n13 · Act 4, the rule changes
> Rules change. System packages are fine now. The rule is replaced, not contradicted. The old wording stays, with the reason it was dropped. So a topic that keeps flipping is easy to spot.

### n14 · The merge, and the constraint expires
> Then json output is merged, and Claude spots that the freeze has ended. In the next session, the rule is listed as expired, and Claude offers to remove it. Never silently.

### n14b · Auto mode blocks `mem forget`; I run it with `!`
> Auto mode won't delete anything just because I said yes. Sensible machine. So I run mem forget myself, and git keeps the history.

### n15 · Close, over the final `git diff .memory`, then the install line
> Rules with a why, a who and a where, kept in your repo. One command to install. Never Say It Twice. Piotr, I'll be in touch about the empire.

## Recording the agent-driven take

The take was run on 9 Dec 2026 with Sonnet: Claude Code in a 110×34 tmux pane, started by `./try-plugin`, every prompt typed in with `tmux send-keys`, recorded with `script --log-timing` into `~/demo/take1-rec/` (`out`, `timing`, plus `prompts.log` with the time of each prompt and `cues.txt`, where each clip goes in the replay). It replays at about 4:15 with pauses capped at 1 s; `scriptreplay` is in Fedora's `util-linux-script`.

1. Open Konsole, make the font big (Ctrl +), and size the window to at least 110×34.
2. Start a tmux session of exactly that size, without a status bar:

   ```bash
   tmux new-session -s replay -x 110 -y 34 \; set-option window-size manual \; set-option status off
   ```

3. Start Spectacle recording that window, then replay inside tmux. The `< /dev/null` matters: without it, the terminal's replies reach `scriptreplay` as keypresses and pause it.

   ```bash
   scriptreplay -t ~/demo/take1-rec/timing -s ~/demo/take1-rec/out -m 1 < /dev/null
   ```

4. In Kdenlive: cut the folder-trust prompt at the start, speed up the two working stretches (yards and stones, about 0:44–1:31 and 2:06–2:55 in the replay) 3–4×, hold frames where a clip needs longer than the screen gives it, and lay the clips from `~/demo/narration/` at the times in `cues.txt` (times there are before the cuts). Aim for 2:59 or less.

What happened in this take, compared with the script:
- Claude proposed the build quirk as a `tooling` rule, not a `gotcha`.
- The next-day session looked up the build rule with `mem show` and built with `./build.sh` straight away. It refused the printed-line change before touching the file, because the constraint was already in the session-start index.
- After the merge, Claude noticed the freeze had ended and warned that the JSON output is still a work in progress.
- **Auto mode blocked `mem forget`** as a destructive action, even after the yes. The rule was then removed with `! mem forget printed-line-frozen`, typed as the developer. That's clip n14b.
