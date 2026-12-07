# Setup and teardown: is installation tested, and what stays behind

**Their words:**

> investigate one more thing for me: setup and tear down. We install the plugin, will everything go in order? Are the tests being done with the plugin preinstalled, or with installation as part of the testing?
>
> teardown - how is the plugin uninstalled? Are any artifacts left? How clean is the parting of ways with the plugin?

**What I did:**
- I checked how the tests load the plugin. `try-plugin`, `scripts/scenarios/run`, the recall benchmark and the trials all use `--plugin-dir solution/`, and every one sets up `.memory/` with a script (`mem init` in `seed.sh` or the runner). Neither the marketplace install nor Claude running `mem init` on its own had ever been tested.
- In a scratch git repo with its own state folder, I ran the hooks before `mem init`. They return `{}` and write nothing, in a git repo and outside one. After `mem init` and a few hooks, I listed every file written.
- In two throwaway Claude config folders (`CLAUDE_CONFIG_DIR` in the scratchpad), I installed the plugin from the local repo and then exactly as the README says (from GitHub). Both installed 0.15.15. The installed copy's `mem` worked on the scratch repo. I then ran `claude plugin uninstall` and listed what was left.
- Found:
  - uninstall leaves the marketplace clone (3.9 MB, until `claude plugin marketplace remove`), each repo's `.memory/` and `CLAUDE.md` block, and `~/.local/state/never-say-it-twice/<repo-id>/`;
  - the `CLAUDE.md` block still tells Claude to use `mem` after the plugin is gone;
  - the README has no uninstall section;
  - this machine has 210 state folders (424K) from the trials.
- My own Claude config wasn't touched. Nothing in the repo was changed apart from this entry.

**Files changed:** this entry.

**Where it stands:** done (an investigation). Waiting for the person: they can choose an uninstall section in the README, a softer wording of the `CLAUDE.md` block, and a live first-run try.
