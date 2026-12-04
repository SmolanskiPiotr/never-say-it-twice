# Discussion: the index is an index

**Their words:**
ok, but isn't index an... index, not the actual record? Something is retrieved from the index, so Claude knows the rule exists and then retrieves the whole rule from the file? That's the very point of an index, isn't it? Discuss before doing anything

**What I did:**
- I agreed, and withdrew my question about adding who and why to the index line.
- I checked `core/select.py`. The digest's index header already tells Claude to run `mem show <id>` when an entry fits, so the design is the one they described.
- I found that the gap in the last rerun came from my own test prompt. It said "Without reading any files or running commands", which forbade the very retrieval step. Claude did what an index is for: it knew the rule existed and offered to fetch it.
- I proposed rerunning session 2 with the plain question, expecting Claude to run `mem show`. I changed nothing, as they asked.

**Files changed:**
- `.worklog/2026-12-04T175157Z-index-discussion.md` (this entry)

**Where it stands:**
Waiting for them: discussion only. The recall/05 step is still ready to commit, and nothing is committed.
