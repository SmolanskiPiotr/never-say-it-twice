# Java trial rerun on 0.12.0: result

**Their words:** none since the last entry. This reply follows the rerun session's report.

**What I did:** The rerun session reported that it had finished and written `docs/trials/java-heavy-rerun.md`. I read the write-up and spot-checked its claims in the rerun project:
- `.memory/principles.toml` has 10 principles, with no `flips`, no `rejected`, and no leftover `require-non-null-arguments`;
- `stats.json` shows `tests-through-test-script` broken 3 times and `no-console-printing` once.

What the session reported:
- Bugs 1, 3 and 5 fixed in practice. Bug 2 not exercised by the same seed, but fixed in a direct check. Bug 4 only partly fixed: Ben's requests were in plain words, so they still counted, and the new offer wording made Claude ask to relax the rule instead of offering a block.
- The `-ea` miss recurred.
- No false positives or added cost from the Bash-write checks (hooks about 0.1 s, as before). Two new low findings: the "never" in the plugin's own name triggers the keyword nudge on `/never-say-it-twice:…` commands, and a read-only `mem show` clears the capture flag.
- Cost: $1.80 over 90 turns for the sittings, $1.91 with the two haikus.
- Both haiku outputs, which I pass on verbatim.

**Files changed:** this entry only (the rerun session wrote `docs/trials/java-heavy-rerun.md`, uncommitted).

**Where it stands:** done. The write-up is uncommitted, and the new low findings aren't fixed.
