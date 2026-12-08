# Demo script as a memory's lifecycle

**Their words:**
I'd like to show more of a lifecycle of using this plugin. Creating the principles and showing them, finding the quirks, updating the rules and removing them. Not just show that the code itself works, but how it works and how it helps the developer.

**What I did:**
- I changed `scripts/make-demo` so the repo starts with no project memory: no `mem init`, no seeded rules. It keeps the unmerged `json-output` branch and the bare remote. I updated its test and the fixtures README to match.
- I rehearsed a 16-turn lifecycle headless with Sonnet and the plugin (under $1). It covered `/mem init`, two principles, `/principles`, a yard added with a NIST citation, a failed `dotnet build` turned into a gotcha, a constraint stated in passing with a scope and an end, and a new session that read the gotcha and used `./build.sh`. The constraint stopped the printed-line change. The NuGet principle was replaced under the same id with `rejected` and `flips = 1`, and after the merge the constraint expired and was removed on a yes.
- I rewrote `docs/demo-script.md` as four acts in about 2:55 (set up and principles; working; the next day; rules change and end), with prompts, what to wait for, voiceover, cuts and rehearsal notes. The push block is left out, and the script says why.
- I ran `scripts/dev-check` (1041 passed) and `./check` (all good), and added a drift-log entry and a context-size row (unchanged).

**Files changed:** scripts/make-demo, tests/test_make_demo.py, fixtures/README.md, docs/demo-script.md, docs/drift-log.md, docs/context-size.md; this work-log entry.

**Where it stands:** merged into `main` from `handin/05-demo-lifecycle`. The desktop recording is the person's, and the first take doubles as the desktop test.
