# README: auto mode and mem forget

**Their words:**
Yes, add it

**What I did:**
- I added two sentences under the README's Commands table: in auto mode, Claude Code's safety check may block Claude's `mem forget` even after the person's yes. To get round it, run `! mem forget <id>` at Claude's prompt, or allow it with a permission rule such as `Bash(mem forget:*)`. Seen in the agent-driven demo take.
- I ran `./check`: all PASS. Then I committed the change.

**Files changed:** README.md, this work-log entry.

**Where it stands:** done. Recording and editing the video is still with the person.
