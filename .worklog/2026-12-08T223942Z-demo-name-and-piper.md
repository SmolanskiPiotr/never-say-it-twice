# Demo name and Piper walkthrough

**Their words:**
change the name to Piotr Smolański please. Walk me through installing piper

**What I did:**
- I set `user.name` to "Piotr Smolański" in the test demo repo (`~/demo/unitly-agent-test`). I also changed the example name in step 3 of `docs/demo-script.md` to match. The two principles already recorded in that repo still say the old name; a fresh take starts clean.
- A helper agent read Piper's docs (OHF-Voice/piper1-gpl and PyPI) and told me: the package is `piper-tts` 1.9.0, the module is now `piper_tts`, voices download with `python3 -m piper_tts.download_voices <voice>`, and `en_US-lessac-medium` is the docs' example voice.
- The system Python is 3.15, which Piper doesn't list, so I wrote the install steps for a uv-made Python 3.13 venv. The person runs them; I installed nothing.
- Then I committed the script change and the earlier work-log entries from today.

**Files changed:** docs/demo-script.md, this work-log entry.

**Where it stands:** waiting for the person to install Piper and pick a voice.
