# Rules checklist

Yes/no checks drawn from [hackathon-brief.md](hackathon-brief.md). Go through them before deciding to deviate from the plan, and before every merge to `main`. Every answer must be **yes**.

## Hard rules
- [ ] **No secrets kept.** Nothing the plugin stores between sessions can hold a secret (`.env` values, keys, tokens). One that does scores 0 for that try.
- [ ] **Plain code.** No obfuscation, minified bundles or generated blobs. Vendored libraries are public and readable.
- [ ] **Every network or model call is explained in the README.** None is planned (the session's own Claude does the thinking). If that changes, the README says so.
- [ ] **No client code or client data** in the repo, the video or the examples.
- [ ] **All code written after kick-off** (4 Dec 2026, 09:00 CET), apart from public libraries or templates.
- [ ] **Claude Code only**, and it runs on **macOS and Linux** (no Windows-only or Linux-only assumptions in the scripts).
- [ ] **Git history not rewritten:** no squash, rebase or force-push.
- [ ] **The CLAUDE.md work-log section is exactly as it came** in the kit.

## The plugin
- [ ] Lives in `solution/` and passes `claude plugin validate solution`.
- [ ] Installs with one command from a fresh checkout (`/plugin install <name> --marketplace <owner>/<repo>`) and needs nothing else installed.
- [ ] Works under `./try-plugin` (only the plugin; no user settings, no auto memory).
- [ ] Editing `CLAUDE.md` is allowed; it only touches its own managed block.
- [ ] What it keeps says **why**, **where it came from**, and **where it applies** (that's how it's scored).
- [ ] If `solution/` changed, `version` in `solution/.claude-plugin/plugin.json` is raised (otherwise installed copies never update).
- [ ] `pip-audit -r solution/vendor/requirements.txt` reports no known vulnerabilities, and `vendor/` matches what `scripts/vendor.sh` produces.

## Still in scope?
- [ ] The work serves one of the six jobs, or a planned extension. Nothing built just because it was interesting.
- [ ] No background processes; failures are shown to the user (our own policy, see [design-notes.md](design-notes.md)).

## Consolidation (before every merge to `main`; how: CLAUDE.md, item 7)
- [ ] No recent fixes contradict each other or circle one problem; if they do, the real defect is named and has its own step.
- [ ] `scripts/context-size` is recorded in `docs/context-size.md`; any growth in what is always loaded, or more than 5% in a skill body or the messages, has a reason in the merge message.

## Hand-in (before the deadline: 9 Dec 2026, 09:00 CET)
- [ ] `./check` passes on `main` with no FAIL.
- [ ] `README.md` is ours: what the plugin does, how to install it, what it writes and where, every network call.
- [ ] `.worklog/` committed.
- [ ] Our Claude Code configuration is committed (`.claude/`).
- [ ] The demo video is under 3 minutes, a screen recording, showing something being caught, what was kept and where it went. The link is ready.
- [ ] The repo is public; `main` holds everything.
