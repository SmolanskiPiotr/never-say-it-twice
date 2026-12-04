# Ingest the project after the move from Windows

**Their words:**
ingest the project please - a handover from a windows box

**What I did:**
- I read `CLAUDE.md`, `docs/handover.md`, `docs/design-notes.md`, `docs/rules-checklist.md`, `docs/drift-log.md`, the README, `check`, `try-plugin` and the plugin and marketplace manifests.
- I checked that the move from Windows left nothing behind: the working tree is clean and level with `origin/main`, no tracked file has CRLF line endings, and `check` and `try-plugin` keep their exec bit.
- I checked the tools for handover step 1: Python 3.15.2 and Claude Code 2.1.332 are installed, `uv` is there; `pytest`, `mypy`, `ruff`, `vulture` and `pylint` are not.
- I ran `./check`: the plugin validates; the two expected FAILs remain (empty `solution/`, README still the brief).
- I gave the person one command to install the dev tools, as the working rules ask, instead of installing them myself.

**Files changed:**
- `.worklog/2026-12-04T125946Z-ingest-handover-fedora.md` (this entry)

**Where it stands:**
Waiting for them: once the dev tools are installed, the next step is handover step 2, checking our hook assumptions against the Claude Code docs.
