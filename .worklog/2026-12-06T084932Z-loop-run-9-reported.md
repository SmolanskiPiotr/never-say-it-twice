# Loop run 9 reported back: one medium bug, fixed on its branch

**Their words:** none since the last entry. This turn started when the run 9 side session finished.

**What I did:** The side session reported that run 9 is committed on `trials/17-node-loop-9` (`9c9c854`, 0.15.10) in its own worktree, and that it didn't merge or push. I read the branch's diff, the drift-log entry and the write-up `docs/trials/node-loop-9.md`. They say: 18 Sonnet sessions at $1.94; both blocks held; quoted text and `--dry-run` went through; the block offer came up and Claude followed it; the fake token reached no local state. One medium bug: a block on a pipe let the same pipe through behind a prefix (`LC_ALL=C`, `time`, `cd … &&`, `( )`). The side session fixed it with `shell.pipelines` and per-pipeline matching, and wrote an orbit check naming the defect (no pipeline unit in the matcher). I haven't run `./check` or the pre-merge checks myself, and I haven't merged.

**Files changed:** this entry only.

**Where it stands:** waiting for them to approve the merge into `main`. I run the pre-merge checks first.
