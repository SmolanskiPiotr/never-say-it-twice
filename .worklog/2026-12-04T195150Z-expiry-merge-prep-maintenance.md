# Preparing the expiry merge: the maintenance pass

**Their words:**
Prepare merge

**What I did:**
- I ran the maintenance scans over the expiry branch. Complexity rules and duplicate-code found nothing; the markers are the same 2 justified `noqa`; vulture flagged only known items.
- Reading the code, I found one repeated piece of logic. Working out an entry's path globs (the scope's paths plus a `path_glob` trigger) and content patterns (the scope's content plus a `content_regex` trigger) is written out in `match._applies`, `expiry.needs` and `expiry.stale`, and `select._command` does the same for command triggers.
- I proposed a tidy step branch, `expiry/03-tidy`, before the merge: three small methods on `Entry` (`path_globs()`, `content_patterns()`, `command_pattern()`) used by all four places. CLAUDE.md rule 2 says to ask first, so I didn't start it.
- The version bump, the rules checklist, `./check`, the plugin try and the merge message are not done yet.

**Files changed:**
- `.worklog/2026-12-04T195150Z-expiry-merge-prep-maintenance.md` (this entry)

**Where it stands:**
Waiting for them: should the tidy step come before the merge?
