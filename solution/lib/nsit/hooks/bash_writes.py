"""Files changed by a Bash command get the same rules as files changed by Edit or Write.

Claude often writes source files through Bash (`sed -i`, `cat > file <<'EOF'`, a python script).
PreToolUse sees only the command text, so path and content rules, and blocks on them, would
never apply to those writes (docs/trials/java-heavy.md, Bug 1). So:

- PreToolUse notes when each Bash call starts (session state, by `tool_use_id`).
- After it (PostToolUse or PostToolUseFailure: a failing command can still have written), the
  files git sees as changed or new that were modified since then are the command's writes.
- Their path and content rules are shown, once per session, like for an edit.
- A block they break can't be refused any more: the change is already on disk. Claude is told
  which rule and file, to undo that change and ask the person, and the break is counted.
  For a block on content, the new text is the lines added since HEAD (a file that already held
  the text isn't a new break). A block on paths alone applies only when the command names the
  file: running the generator that owns `generated/` is the right way to change it.
"""

from __future__ import annotations

import os
import time
from typing import TYPE_CHECKING, Any

from nsit.core import match, texts
from nsit.core.model import Entry, Kind
from nsit.core.select import CHARS_PER_TOKEN
from nsit.hooks import common, enforce
from nsit.io import git
from nsit.io.files import read_head
from nsit.io.store import MEMORY_DIR

if TYPE_CHECKING:
    from pathlib import Path

    from nsit.hooks.runner import HookContext

STARTED = "bash_started_ns"  # session key: tool_use_id -> when that Bash call started (ns)
# File times come from the kernel's coarse clock, which can trail time.time_ns() by a tick
# (a few ms), so a write right after the start could look older than it is.
CLOCK_SLACK_NS = 50_000_000


def started(ctx: HookContext) -> None:
    """PreToolUse, for a Bash call that will run: note when it starts."""
    current, call = ctx.session, ctx.payload.get("tool_use_id")
    if current is None or not isinstance(call, str):
        return
    now = time.time_ns()
    current.change(STARTED, lambda old: {**(old if isinstance(old, dict) else {}), call: now})


def after(ctx: HookContext, command: str) -> dict[str, Any]:
    """After a Bash call: the rules for the files it wrote, and any block it broke."""
    since = _take_start(ctx)
    if since is None:
        return {}
    paths = _written_since(ctx, since - CLOCK_SLACK_NS)
    if not paths:
        return {}
    candidates = [e for e in common.load(ctx).entries if e.kind is not Kind.PRINCIPLE]
    max_bytes = ctx.settings.matching.max_scan_bytes
    added = _added_lines(ctx, paths)
    in_head = common.committed(ctx, candidates, paths)
    broken: dict[str, list[Entry]] = {}
    shown: dict[str, list[Entry]] = {}
    for path in paths:
        new = added.get(path)
        text = read_head(ctx.root / path, max_bytes)
        committed = path in in_head
        blocks = _blocks(candidates, path, text if new is None else new, command, committed)
        if blocks:
            broken[path] = blocks
        found = match.for_file(candidates, path, text, committed)
        shown[path] = [e for e in found if e not in blocks]
    return _answer(ctx, broken, shown)


def _take_start(ctx: HookContext) -> int | None:
    current, call = ctx.session, ctx.payload.get("tool_use_id")
    if current is None or not isinstance(call, str):
        return None
    noted = current.load().get(STARTED)
    if not isinstance(noted, dict) or call not in noted:
        return None  # no start noted (a mem command, a refused call): write nothing
    found: list[Any] = []

    def drop(old: Any) -> dict[str, Any]:
        calls = dict(old) if isinstance(old, dict) else {}
        found.append(calls.pop(call, None))
        return calls

    current.change(STARTED, drop)
    value = found[0] if found else None
    return value if isinstance(value, int) else None


def _written_since(ctx: HookContext, since_ns: int) -> list[str]:
    """Repo-relative files git sees as changed or new, modified at or after `since_ns`, outside
    .memory/; none if there are more than the setting allows (a build's output, not a write)."""
    listed = git.run(
        ["ls-files", "-m", "-o", "--exclude-standard", "-z"],
        ctx.root,
        ctx.settings.git.timeout_s,
    )
    if not listed:
        return []
    found = []
    for name in dict.fromkeys(n for n in listed.split("\0") if n):
        if name.startswith(f"{MEMORY_DIR}/") or not _modified_since(ctx.root / name, since_ns):
            continue
        found.append(name)
    return found if len(found) <= ctx.settings.matching.max_bash_written_files else []


def _modified_since(path: Path, since_ns: int) -> bool:
    try:
        return os.stat(path).st_mtime_ns >= since_ns
    except OSError:
        return False  # deleted: nothing written to check


def _added_lines(ctx: HookContext, paths: list[str]) -> dict[str, str]:
    """For tracked files, the lines added since HEAD; untracked files are left out (all new)."""
    diff = git.run(
        ["diff", "--no-color", "--no-ext-diff", "-U0", "HEAD", "--", *paths],
        ctx.root,
        ctx.settings.git.timeout_s,
    )
    added: dict[str, list[str]] = {}
    current: str | None = None
    for line in (diff or "").splitlines():
        if line.startswith("+++ "):
            target = line[4:]
            current = target[2:] if target.startswith("b/") else None
            if current is not None:
                added.setdefault(current, [])
        elif current is not None and line.startswith("+"):
            added[current].append(line[1:])
    return {path: "\n".join(lines) for path, lines in added.items()}


def _blocks(
    entries: list[Entry], path: str, new_text: str, command: str, committed: bool
) -> list[Entry]:
    found = match.blocks_for_file(entries, path, new_text, committed)
    return [e for e in found if e.content_patterns() or _names(command, path)]


def _names(command: str, path: str) -> bool:
    """Whether the command names the file (its repo path or its file name)."""
    return path in command or os.path.basename(path) in command


def _answer(
    ctx: HookContext, broken: dict[str, list[Entry]], shown: dict[str, list[Entry]]
) -> dict[str, Any]:
    limit = ctx.settings.session_start.max_tokens * CHARS_PER_TOKEN
    parts = []
    for path, entries in shown.items():
        fresh = common.not_yet_shown(ctx, entries)
        if fresh:
            parts.append(texts.rules_for_bash_write(path, fresh, limit))
    event = str(ctx.payload.get("hook_event_name") or "PostToolUse")
    answer: dict[str, Any] = {}
    if broken:
        rules = list({common.key(e): e for es in broken.values() for e in es}.values())
        enforce.broken(ctx, rules)
        reason = texts.bash_write_broke_block(broken)
        if event == "PostToolUse":
            answer["decision"] = "block"  # puts the reason right next to the command's result
            answer["reason"] = reason
        else:
            parts.insert(0, reason)  # PostToolUseFailure takes context only
        answer["systemMessage"] = texts.bash_write_notice(sorted({e.id for e in rules}))
    if parts:
        answer["hookSpecificOutput"] = {
            "hookEventName": event,
            "additionalContext": "\n".join(parts),
        }
    return answer
