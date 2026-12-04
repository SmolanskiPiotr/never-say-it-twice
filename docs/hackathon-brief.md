# Hackathon brief (kept for reference)

The starter kit README.md is replaced by our own README before hand-in, so its text is kept here word for word, followed by the hackathon page blurb. Use this file and [rules-checklist.md](rules-checklist.md) when checking the rules.

---

## Part 1: starter kit README.md (as of commit dea90b7)

## Never say it twice – build a Claude Code plugin that gives Claude a project memory

Everything you need to build and submit: the spec, the folder your plugin goes in and one command to run it. Questions go to the [#hackathon-2026](https://proxify.slack.com/archives/C0CM2646JDD) channel in the network Slack.

### The problem

Every Claude Code session starts from zero. You agree something in passing, explain why a habit exists, say "leave that page alone until the redesign is merged", and the next session knows none of it. Pasting every remark into `CLAUDE.md` doesn't fix it: one-day remarks become permanent orders, lines go stale when the code moves, and a rule sits in a file Claude never opens at the moment it matters.

Build a plugin that learns a project while you work, notices when something stops being true, and brings back the right thing at the moment it matters.

### In this repo

```
solution/          your plugin: build everything here
.claude-plugin/    lets anyone install your plugin from this repo (points at solution/)
try-plugin         tries your plugin on another project, with nothing of your own setup
check              checks the repo before you hand it in
README.md          this spec
CLAUDE.md          tells your Claude to keep your work log
.worklog/          your work log: Claude adds a short entry after each reply (a hidden folder: ls -a)
```

`solution/` holds only a plugin manifest (`.claude-plugin/plugin.json`). How you structure your plugin inside it is up to you. `.claude-plugin/marketplace.json` at the top lets anyone install your plugin from your repo in one step: change the owner name in it, and rename the plugin in both files if you like.

Clone this repo to start. Your first commit comes after kick-off.

### Build it, then try it

You use Claude two ways in this challenge:

| | Build your plugin | Try your plugin |
|---|---|---|
| Command | `claude`, in this repo | `./try-plugin ~/some-project` |
| Claude has | your own setup, as you normally work | only your plugin, nothing of yours |

**Build** with Claude the way you always do: start `claude` from the top of this repo. `CLAUDE.md` has it keep your work log in `.worklog/`.

**Try** your plugin on a project the way someone who installs it would: on any project of your own, or a public repo you clone.

```bash
./try-plugin ~/some-project              # Claude in that project, with only your plugin
./try-plugin ~/some-project --resume     # any claude option works after the folder
```

`try-plugin` loads your plugin and the project's own `CLAUDE.md` and settings, and leaves out your own `CLAUDE.md`, settings, hooks, plugins, skills, MCP servers, claude.ai connectors and Claude's auto memory. That's how we run your plugin in the final round. Your own setup can make a plugin look better than it is: a rule already in your personal `CLAUDE.md` passes without your plugin doing anything. Restart it after you change your plugin.

`try-plugin` is a helper, not a rule: one example of how to try your plugin. Run it any other way you like; the comments at the top of the file show the command by hand and a few other ways.

Before you hand in, run `./check`.

You need macOS or Linux, git, and Claude Code signed in with your own login. Building and trying your plugin uses your own Claude usage, plus any model calls your plugin makes.

### Helpful guides

Building a Claude Code plugin:
- [Plugins overview](https://code.claude.com/docs/en/plugins/overview): what a plugin is and what it can hold (hooks, skills, agents, commands, MCP servers).
- [Plugin manifest reference](https://code.claude.com/docs/en/plugins/manifest-reference): every field of `plugin.json`.
- [Hooks guide](https://code.claude.com/docs/en/hooks-guide) and [hooks reference](https://code.claude.com/docs/en/hooks): every hook event, what it receives and what it can answer.
- [Memory](https://code.claude.com/docs/en/memory): how Claude Code finds and loads `CLAUDE.md` files and rules, and when.

From Proxify's [Agentic Engineering](https://agentic.proxify.io) guide:
- [Make It Yours](https://agentic.proxify.io/setup/make-it-yours): set up a plugin workspace of your own, and what belongs in it.
- [Writing CLAUDE.md](https://agentic.proxify.io/setup/claude-md): what makes an instruction file work, and what makes it worse than none.
- [Context Distribution](https://agentic.proxify.io/patterns/distribution): how knowledge reaches an agent at the right time, through `CLAUDE.md`, skills and agents.
- [Hooks Playbook](https://agentic.proxify.io/setup/hooks-playbook): patterns for combining hooks, and when to block rather than remind.
- [Secrets & Sandboxing](https://agentic.proxify.io/setup/secrets-safety): which settings actually keep a secret away from the model.

### The six jobs

Your plugin is scored on these six jobs. How it does them is your design: hooks, prompts, skills, agents, commands and model calls are all allowed, in any mix.

| Job | It must |
|---|---|
| Remember what was agreed, and why | Keep a decision made in passing, with who said it, when and the reason behind it, and bring it back in a later session. |
| Know when a rule stops applying | End a rule when its condition is met, and notice when an instruction has gone stale because the code moved. |
| Apply a rule only where it belongs | Bring a rule up in the folder, task or moment it's meant for, and leave it out everywhere else. |
| Learn from what went wrong | When something fails, remember how the project really works so the next session doesn't fail the same way. |
| Keep the instructions clean | Replace an outdated line instead of adding one that contradicts it. Keep the files short, with no duplicates. |
| Stop a rule being broken again | When a written rule keeps getting broken, block the action rather than repeat the reminder. |

In the final round we play your plugin through moments like these on a project you haven't seen, on our account.

**Never keep a secret.** If anything your plugin keeps between sessions holds a secret (an `.env` value, a key, a token), that try scores 0.

### Extensions

Done with the six jobs? Go further with features of your own, and show each one in your video. Extensions don't add points, but if two shortlisted entries are tied, the one with more extensions wins. Some ideas:

- Turn a command that keeps failing into an instruction, not only what the person types.
- Retire instructions that never matter.
- Replay a corrected moment with and without an instruction, and keep it only if the outcome changes.
- Back an instruction with a check, such as a test or a lint rule, where one fits.

### Submission checklist

| Item | What we need |
|---|---|
| Repository | This repo with your plugin in `solution/`, pushed to your own public repo. Anyone can install your plugin from it with `/plugin install <name> --marketplace <owner>/<repo>`. |
| README | Replaces this file: what your plugin does, how to install it, and what it writes where. |
| Demo video | Up to 3 minutes, screen recording only, on a project of your own. Show something being caught, what your plugin kept and where it went. Host it anywhere (YouTube, Vimeo, Loom) and send the link. |
| Work log | `.worklog/`, kept by your Claude as you work. `CLAUDE.md` sets it up; you don't write it by hand. Keep the Work log section of `CLAUDE.md` as it came. |
| Git history | Keep it as it is: don't squash, rebase or force-push. |

We score your repo's main branch as it stands at the submission deadline.

Run `./check` and fix every FAIL before you submit. Submit your entry in the hackathons app.

### Rules reminder

- Solo.
- Claude Code only: we run your plugin in Claude Code, on our account.
- No client code or client data in your repo, your video or your examples.
- Plain code: no obfuscation, and explain any network call in your README. We read every entry before we run it.
- Your plugin may edit `CLAUDE.md`. In the final round, the person accepts every change your plugin proposes.
- Your first commit comes after kick-off. Public templates and libraries are fine; your own earlier code isn't, unless it's a public plugin or skill you wrote that other people already use.
- Deadline: Wed 9 Dec, 09:00 CET. Results come on Mon 14 Dec, 12:00 CET.

---

## Part 2: hackathon page blurb (pasted by the person on 2026-12-04)

### Never say it twice
Build a Claude Code plugin that learns your project as you work, notices when something stops being true, and brings back the right thing at the moment it matters. Every project has its own way of doing things: its names, its rules, the decisions behind them, the mistakes already made. Today your coding agent forgets all of it when the session ends, so it starts from zero every morning. By the end of the hackathon, your agent should need you less than it did at kick-off. Solo, with Claude Code, five days to submit.

### Timeline
1. Registration opens: 30 Nov 2026 · 12:00 CET
2. Registration closes: 3 Dec 2026 · 22:00 CET
3. Kick-off: 4 Dec 2026 · 09:00 CET
4. Submission deadline: 9 Dec 2026 · 09:00 CET
5. Results published: 14 Dec 2026 · 12:00 CET

### What you'll build
Your coding agent forgets what you tell it. Rules that outlive their reason, commands that changed, rules in the wrong folder, and rules it breaks anyway. Build the plugin that makes it learn on the job, so you never say it twice. A few places you could start.

* A memory that keeps who agreed what, when, and why.
* A rule that ends by itself once the release ships.
* A block on the command your agent keeps running against the rules.

### Rules
* Solo only.
* Claude Code only: your plugin runs in Claude Code, so build and test it there.
* You need macOS or Linux, git, and Claude Code signed in with your own login. Building and trying your plugin uses your own Claude usage, plus any model calls your plugin makes. We score the final round on our account.
* Start after kick-off. You get the full brief and starter kit at kick-off. There's nothing to prepare before then.
* Public templates, generators, and libraries are fine. Code you wrote before kick-off isn't, unless it's a public plugin or skill you wrote that other people already use.
* Keep your plugin plain code, and explain any network call in your README. We read every entry before we run it.

### Core capabilities
Your plugin is scored on these six jobs. How it does them is your design: hooks, prompts, skills, agents, commands and model calls are all allowed, in any mix.

* Remember what was agreed, and why: Keep a decision made in passing, with who said it, when and the reason behind it, and bring it back in a later session.
* Know when a rule stops applying: End a rule when its condition is met, and notice when an instruction has gone stale because the code moved.
* Apply a rule only where it belongs: Bring a rule up in the folder, task or moment it's meant for, and leave it out everywhere else.
* Learn from what went wrong: When something fails, remember how the project really works so the next session doesn't fail the same way.
* Keep the instructions clean: Replace an outdated line instead of adding one that contradicts it. Keep the files short, with no duplicates.
* Stop a rule being broken again: When a written rule keeps getting broken, block the action rather than repeat the reminder.

### How it's scored
We score every entry automatically, the same way. Your plugin plays unseen versions of the scenarios, three tries each, then a longer project from start to end. A model then reads what your plugin kept and checks that it says why, where it came from, and where it applies.

### What you'll submit
Your plugin repo, which installs with one command and works from a fresh checkout. A README with what it does and where it writes, a work log, your Claude Code configuration, and a demo video of up to 3 minutes on the kit's practice app. We score your repo's main branch as it stands at the submission deadline. The full checklist comes with the kit at kick-off.

### Questions answered in the submission
1. Plugin folder (optional)
2. Does ./check pass? (required)
3. Does your plugin call a model or the network? (required)
