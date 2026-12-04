---
name: gotchas
description: List this project's gotchas (never-say-it-twice), grouped by where they apply. Read-only.
disable-model-invocation: true
allowed-tools: Bash(mem:*)
---

Run `mem list --kind gotcha --full`. Each line ends with where the gotcha applies, in brackets
(paths, file contents, a command, or a task). Group the gotchas by that, and show each as:

**[id]** what goes wrong, and what works instead
*Why:* the reason. *Said by* name, date.

If there are none, say so and mention that a gotcha records a trap so the next session doesn't
fall into it, recorded with `/mem`. Don't change anything.
