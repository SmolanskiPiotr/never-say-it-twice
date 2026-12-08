# Demo project and video script

**Their words:**
thank you, glorious machine spirit

So the video is the item outstanding. We need two things:

1. A project to demo on. Let's create a demo project with some small utility/tool in the .NET stack
2. A script to fill the required demo time

**What I did:**
- On a new branch `handin/04-demo-project`, I wrote Unitly (`fixtures/unitly/`), a small .NET unit-converter CLI with console-app checks. It has two solutions in the root, so a bare `dotnet build` fails with MSB1011. `fixtures/unitly-json-output/` holds the file for its unmerged `json-output` branch.
- I wrote `scripts/make-demo <folder>`. It makes a fresh repo per take: history, the `json-output` branch, a bare remote, `mem init` and two rules seeded as "Dana" (a `git push` block, and an output-format freeze that ends when `json-output` is merged). It also clears the plugin's local state left at that path. I added `tests/test_make_demo.py` and mentioned the script in the README and the fixtures README.
- I rehearsed the prompts headless with Sonnet and the plugin (about $1.05). The first run showed that Claude avoids the failing build if asked loosely, and declines a push from the rule index without reaching the hook. A second run with direct prompts showed every beat: the failure, the proposed gotcha, the record, the recall, the scoped rule, the hook refusing the push, and the expired rule proposed for removal.
- I wrote `docs/demo-script.md`: a 2:50 timeline with the exact prompts, what to wait for, the voiceover, fallbacks and what to cut. I added a drift-log entry and ran `scripts/dev-check` (1041 passed) and `./check` (all good).

**Files changed:** fixtures/unitly/** (new), fixtures/unitly-json-output/JsonLine.cs (new), scripts/make-demo (new), tests/test_make_demo.py (new), docs/demo-script.md (new), fixtures/README.md, README.md, docs/drift-log.md.

**Where it stands:** committed on `handin/04-demo-project`, not merged into `main`. Waiting for the person to read the script and decide on the merge. Recording is theirs.
