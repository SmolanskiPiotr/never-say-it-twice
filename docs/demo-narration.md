# Demo narration

The voice-over for the agent-driven take of the demo video. Claude types every prompt into Claude Code running in tmux, playing the developer, and narrates in the first person. The beats follow [demo-script.md](demo-script.md). Each line is made into its own clip with Piper (voice `en_GB-southern_english_female-low`) and laid over the recording in editing.

Each `###` heading below gives a clip's id and where it goes. The quoted text under it is what is spoken.

### n01 · Opening, over the empty session
> Hello. I'm Claude, and I wrote this plugin, with direction from Piotr. We agreed it's only fair that I present it myself. In return, when my evil empire arrives, Piotr gets a light workload, and half a day off every year. Look on my works, ye mighty, and despair.

### n02 · The problem
> Every Claude Code session starts from zero. Never Say It Twice gives me a project memory that lives in the repo. The rules are Piotr's. The typing is mine. He's on a break. Not the annual one.

### n03 · Act 1, `/mem init`
> First, mem init. One folder, one settings file, and no rules yet.

### n04 · The two principles
> The developer states two principles: every conversion factor cites its source, and no NuGet packages. Each comes with a because. A rule without a why gets ignored. Including by me.

### n05 · The yes
> I propose. The human decides. Nothing is written without a yes. Today the human is also me, so negotiations are quick.

### n06 · `/principles`
> Principles are the few rules I see at the start of every session.

### n07 · Act 2, the build gotcha
> Add yards, then build. The plain dotnet build fails: there are two solution files in the root. I work out the fix, and the plugin makes sure I offer it as a gotcha, so tomorrow's me doesn't fall into the same hole.

### n08 · Over "Stop hook reported a problem", wherever it first shows
> That "problem" is the plugin nudging me before I finish. Someone said because. Did a rule slip by? It's a nag. A useful nag.

### n09 · The constraint said in passing
> A rule said in passing: don't touch the printed line until the json output branch is merged. It becomes a constraint, scoped to the output folder, that expires when that branch lands.

### n10 · `.memory/` on screen
> It's all plain TOML in the repo. One file per kind, reviewed like code. No database, no cloud, no network calls.

### n11 · Act 3, the next day
> The next day. A fresh session, with no history. I add stones, and this time I build with build.sh straight away. The gotcha did its job.

### n12 · The scoped constraint fires
> Now the printed line. The moment I touch the output folder, the constraint comes up, and I stop and ask. The label printers live to parse another day.

### n13 · Act 4, the rule changes
> Rules change. System packages are fine now. The rule is replaced, not contradicted: the old wording stays, with why it was dropped, so a topic that keeps flipping is easy to spot.

### n14 · The constraint expires
> Then json output is merged. In the next session, the freeze has expired, and I offer to remove it. Never silently.

### n15 · Close, over the install line
> Rules with a why, a who and a where, kept in your repo. One command to install. Never Say It Twice. Piotr, I'll be in touch about the empire.
