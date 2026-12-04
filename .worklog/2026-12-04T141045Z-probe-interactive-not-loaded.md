# Interactive probe run: the plugin did not load

**Their words:**
[pasted: screenshot of an interactive Claude Code session in a temp folder: "run false with Bash" ran and failed, with no probe message shown; "/mem doctor" gave "Unknown command: /mem" and "Args from unknown skill: doctor"; one start-up notice hidden]

**What I did:**
- I checked their scratch folder: it holds only `.git`, with no `probe-log.jsonl`. So the probe's hooks never ran, which means the plugin wasn't loaded in that session. Their screenshot does not show the probe misbehaving.
- My guess at the cause is the placeholder path `/full/path/to/tests/probe` in the probe README, or a relative path. I couldn't confirm it: the Terminal panel had no shell to read.
- I changed `tests/probe/README.md` to a one-line command that builds the full path from the repo top, plus a note on how to tell the plugin didn't load.
- I asked them to run it again, and to check the hidden start-up notice if it still fails.

**Files changed:**
- `tests/probe/README.md`
- `.worklog/2026-12-04T141045Z-probe-interactive-not-loaded.md` (this entry)

**Where it stands:**
Waiting for them to rerun the interactive check. The headless results stand. Nothing is committed.
