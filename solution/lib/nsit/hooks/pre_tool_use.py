"""PreToolUse: bring up the rules for a file at the moment Claude reads or edits it.

For Read, Edit, Write, MultiEdit and NotebookEdit, the hook works out the file's repo-relative
path and its text (what is on disk, plus the new text being written) and finds the rules whose
paths, path trigger, content regex or content trigger match. Each rule is shown once per session,
as additionalContext just before the tool runs, and counted in the local stats.

For Bash, it only notes when Claude runs `mem` (see capture.py); matching commands against rules
comes in a later step (failures/02).
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any, Mapping

from nsit.core import match, texts
from nsit.core.model import Kind
from nsit.core.select import CHARS_PER_TOKEN
from nsit.hooks import capture, common
from nsit.io import clock, session, stats
from nsit.io.store import MEMORY_DIR

if TYPE_CHECKING:
    from nsit.hooks.runner import HookContext

FILE_TOOLS = frozenset({"Read", "Edit", "Write", "MultiEdit", "NotebookEdit"})
# tool_input fields that hold new text for the file
NEW_TEXT_FIELDS = ("content", "new_string", "new_source")


def handle(ctx: HookContext) -> dict[str, Any]:
    tool = ctx.payload.get("tool_name")
    tool_input = ctx.payload.get("tool_input")
    if not isinstance(tool_input, dict):
        return {}
    if tool == "Bash" and isinstance(tool_input.get("command"), str):
        capture.mem_ran(ctx, tool_input["command"])
        return {}
    if tool not in FILE_TOOLS:
        return {}
    raw_path = tool_input.get("file_path") or tool_input.get("notebook_path")
    path = match.relative(raw_path, ctx.root) if isinstance(raw_path, str) else None
    if path is None or path.startswith(f"{MEMORY_DIR}/"):
        return {}  # outside the repo, or the memory's own files

    text = file_text(ctx.root / path, tool_input, ctx.settings.matching.max_scan_bytes)
    candidates = [e for e in common.load(ctx).entries if e.kind is not Kind.PRINCIPLE]
    matched = match.for_file(candidates, path, text)
    if ctx.state_dir is not None and matched:
        already = session.load(ctx.state_dir, ctx.session_id).get(session.SHOWN) or []
        matched = [e for e in matched if e.id not in already]
        lock_s = ctx.settings.state.lock_timeout_s
        ids = [e.id for e in matched]
        session.add_all(ctx.state_dir, ctx.session_id, session.SHOWN, ids, lock_s)
        stats.record(ctx.state_dir, ids, stats.SHOWN, clock.now_utc(), lock_s)
    if not matched:
        return {}
    limit = ctx.settings.session_start.max_tokens * CHARS_PER_TOKEN
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "additionalContext": texts.rules_for_file(path, matched, limit),
        }
    }


def file_text(path: Path, tool_input: Mapping[str, Any], max_bytes: int) -> str:
    """What the file holds now (up to max_bytes), plus any new text the tool is writing."""
    parts = []
    try:
        with path.open("rb") as f:
            parts.append(f.read(max_bytes).decode("utf-8", errors="replace"))
    except OSError:
        pass  # a new file, or one we can't read: match on the new text alone
    parts += [v for k in NEW_TEXT_FIELDS if isinstance(v := tool_input.get(k), str)]
    edits = tool_input.get("edits")
    if isinstance(edits, list):
        parts += [e["new_string"] for e in edits if isinstance(e, dict) and "new_string" in e]
    return "\n".join(str(p) for p in parts)[: max_bytes * 2]
