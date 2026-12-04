# Probe plugin

A throwaway plugin for checking Claude Code behaviour that the design relies on (see `docs/claude-code-facts.md`). It isn't part of the real plugin and never ships.

- `hooks/log.py` appends every Bash PreToolUse, PostToolUse and PostToolUseFailure payload to `probe-log.jsonl` in the project folder. PreToolUse and PostToolUseFailure also return a `systemMessage`.
- `skills/mem` answers `PROBE-MEM-SKILL-OK args=[…]`.

Run it on a scratch git repo, never on this one. Start from the top of this repo, so `$repo` is right:

```bash
repo="$PWD"; cd "$(mktemp -d)" && git init -q && CLAUDE_CODE_DISABLE_AUTO_MEMORY=1 claude --setting-sources project,local --plugin-dir "$repo/tests/probe"
```

If the plugin didn't load, `/mem` is an "Unknown command" and no `probe-log.jsonl` appears in the scratch folder. Check the path first, and the start-up notices (Ctrl+O).

Then ask Claude to run `false` with Bash, and type `/mem doctor`.
