# R&D: commands that hide their exit code

**Their words:**

> we have some time to play with this so instead of guessing, let's just test. Run some R&D on this, note the results and if the cost is worth the payoff

**What I did:**
- **Offline analysis** of today's headless transcripts. 76% of build/test commands hid their exit code. The hooks saw 6 failures, reading printed exit codes would catch 13 more, and about 7 were hidden with no code printed.
- **Prototype** of four options on a throwaway branch `rnd/masked-exit-codes` (4430f6a, not for merge), switched by an environment variable: read printed codes, a note at PreToolUse, refuse, read+note.
- **Headless matrix**: 60 runs on fresh fixture copies (dotnet quirk, an ordinary bug fix, a flaky platform race) × 5 modes × 4 repeats, capturing cost and turns. Each run cost about half a cent.
- **Results:**
  - read: failures seen went from 25% to 60%;
  - note: no effect;
  - deny: 100% seen, but about +50% turns, and 32% of its refusals hit ordinary exploration;
  - no false proposals in any mode.
- I wrote it up in `docs/rnd/masked-exit-codes.md` with a cost-vs-payoff verdict, and added a drift-log entry.

**Files changed:** docs/rnd/masked-exit-codes.md (new), docs/drift-log.md; on the R&D branch: the prototype in solution/lib/nsit/hooks/pre_tool_use.py and hooks/failures.py, and the scripts in docs/rnd/masked-exit-codes/.

**Where it stands:** the R&D is done and committed on suspicions/03-hooks (not merged, not pushed). Waiting for their choice of what to build.
