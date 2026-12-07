**Their words:**

do the leftover. Give me a no-nonsense impact of long_turns measurement.

**What I did:**

- On branch `handin/03-leftover-block` I wrote a failing test, then added one sentence to the top of the `CLAUDE.md` block that `mem init` writes. It says that if `mem` is not on PATH, the plugin isn't installed for you: ignore the section, and don't look for it or install it. I trimmed it after a first version took the block from 123 to 160 words; it is now 149. Version 0.15.18, 1037 tests pass, ruff clean.
- I ran a probe without the plugin: haiku in a fresh py fixture with the block, old wording against new, 2 runs each for two prompts (8 runs, about $0.04). With "what rules does the memory have, then run the tests", no run looked for `mem`. With "remember this: run tests with make test", every run checked `which mem` once, then wrote the rule into `CLAUDE.md` as plain text. The old and new wording behaved the same.
- Because the problem didn't reproduce and the block is always loaded, I committed the change on the branch but did not merge it. The person decides.
- I gave my assessment of measuring `long_turns` in the reply.

**Files changed:** on the unmerged branch: `solution/lib/nsit/init_command.py`, `solution/.claude-plugin/plugin.json`, `tests/test_init_and_read.py`. On `main`: this entry only.

**Where it stands:** waiting for them: merge the block change or drop it.
