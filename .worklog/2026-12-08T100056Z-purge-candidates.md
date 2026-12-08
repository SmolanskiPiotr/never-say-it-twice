# Purge candidates before hand-in

**Their words:**
please do. Also run a purge of all the artifacts NOT mandated by reqs. Test run results, anything that's just temp detritus but made its way into repo. Give me a list beforehand and reference rules if purge is allowed

**What I did:**
- I fixed the stale line in `docs/design-notes.md` (it said `tomli_w` is vendored; writing uses the plugin's own `core/tomlwrite.py`). I committed that together with the previous work-log entry as 1170ff1.
- I scanned every tracked file outside `.worklog/` for leftovers: logs, JSON outputs, scratch or temp files, build output, and tracked files that `.gitignore` should exclude. I found none. The only JSON files are manifests, hook configs and two test payloads that `tests/test_failures.py` reads.
- I listed the files that aren't required but could go (trial reports, the probe plugin, finished plan and review docs, old handover blocks), checked what refers to each, and matched them against the rules on what may be deleted. I deleted nothing: the person asked for the list first.

**Files changed:** docs/design-notes.md (committed in 1170ff1), this work-log entry.

**Where it stands:** waiting for the person to decide what, if anything, to purge.
