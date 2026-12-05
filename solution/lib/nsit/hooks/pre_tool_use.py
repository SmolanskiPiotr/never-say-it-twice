"""PreToolUse: bring up the rules for a file at the moment Claude reads or edits it.

For Read, Edit, Write, MultiEdit and NotebookEdit, the hook works out the file's repo-relative
path and its text (what is on disk, plus the new text being written) and finds the rules whose
paths, path trigger, content regex or content trigger match. Each rule is shown once per session,
as additionalContext just before the tool runs, and counted in the local stats.

For Bash, it finds the rules whose `command_regex` matches the command (or any command in its
chain) and shows them the same way, before the command runs. `mem` itself brings up no rules: the
rules see the rest of the chain only. A `mem` write also clears the capture flag (capture.py).

A rule with strength = "block" refuses a matching command or file edit instead, and a command
rule Claude was already told about counts as broken (see enforce.py).

Guards for the check-script trust list (approving a check is the person's decision): Claude's
`mem trust`, any Bash command naming trust.json, and file tools writing into the state folder
are refused. These stop Claude doing it by habit or on a planted instruction; they are not a
sandbox (docs/code-review.md, "Security audit").
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import TYPE_CHECKING, Any, Mapping

from nsit.core import match, shell, texts
from nsit.core.model import Entry, Kind, Strength
from nsit.core.select import CHARS_PER_TOKEN
from nsit.hooks import bash_writes, capture, common, enforce, same_code
from nsit.io import trust
from nsit.io.files import read_head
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
        return _for_command(ctx, tool_input["command"])
    if tool not in FILE_TOOLS:
        return {}
    return _for_file(ctx, str(tool), tool_input)


def _for_file(ctx: HookContext, tool: str, tool_input: Mapping[str, Any]) -> dict[str, Any]:
    raw_path = tool_input.get("file_path") or tool_input.get("notebook_path")
    if tool != "Read" and isinstance(raw_path, str) and _in_state_dir(ctx, raw_path):
        return enforce.refuse(
            texts.state_write_by_claude(),
            texts.guarded_notice("Claude can't write into the plugin's local state folder"),
        )
    path = match.relative(raw_path, ctx.root) if isinstance(raw_path, str) else None
    if path is None or path.startswith(f"{MEMORY_DIR}/"):
        return {}  # outside the repo, or the memory's own files

    max_bytes = ctx.settings.matching.max_scan_bytes
    new = new_text(tool_input, max_bytes)
    candidates = _candidates(ctx)
    committed = path in common.committed(ctx, candidates, [path])
    blocks = match.blocks_for_file(candidates, path, new, committed) if tool != "Read" else []
    if blocks:
        return enforce.deny(ctx, blocks)
    text = read_head(ctx.root / path, max_bytes) + "\n" + new
    matched = common.not_yet_shown(ctx, match.for_file(candidates, path, text, committed))
    if not matched:
        return {}
    return _context(texts.rules_for_file(path, matched, _limit(ctx)))


# `mem trust <script>` run by Claude: approving a check is the person's decision.
TRUST_BY_CLAUDE = re.compile(r"\bmem\b[^;&|\n]*\btrust\s+\S")


def _for_command(ctx: HookContext, command: str) -> dict[str, Any]:
    if trust.TRUST_FILE in command:  # the one state file whose change makes code run
        return enforce.refuse(
            texts.state_write_by_claude(),
            texts.guarded_notice("Claude can't touch the check-script trust list"),
        )
    if TRUST_BY_CLAUDE.search(command):
        return enforce.refuse(
            texts.trust_by_claude(),
            texts.guarded_notice("only you can approve a check script (`mem trust`)"),
        )
    chain = shell.split(command)
    if any(capture.is_mem_write(p.text) for p in chain.parts):
        capture.mem_ran(ctx)
    # The rules see the chain without its `mem` commands: an entry's own text (in the heredoc
    # or the arguments) must not trigger or block the rule it records.
    others = [p for p in chain.parts if not capture.is_mem(p.text)]
    if not others:
        return {}
    ruled = shell.joined(others) if len(others) < len(chain.parts) else command
    found = match.for_command(_candidates(ctx), ruled)
    blocks = [e for e in found if e.strength is Strength.BLOCK]
    if blocks:
        return enforce.deny(ctx, blocks)
    bash_writes.started(ctx)
    same_code.before(ctx, command)
    offers = enforce.command_breaks(ctx, found, ruled)  # before marking shown: a first isn't one
    matched = common.not_yet_shown(ctx, found)
    parts = [texts.rules_for_command(matched, _limit(ctx))] if matched else []
    return _context("\n".join(parts + offers)) if parts or offers else {}


def _candidates(ctx: HookContext) -> list[Entry]:
    """The rules that can apply to a single call: all but principles (those are in the digest)."""
    return [e for e in common.load(ctx).entries if e.kind is not Kind.PRINCIPLE]


def _in_state_dir(ctx: HookContext, raw_path: str) -> bool:
    """Whether the path is in the plugin's local state (the trust list lives there)."""
    if ctx.state_dir is None:
        return False
    target = Path(raw_path) if Path(raw_path).is_absolute() else ctx.root / raw_path
    folder = ctx.state_dir.resolve()
    resolved = target.resolve()
    return resolved == folder or folder in resolved.parents


def _limit(ctx: HookContext) -> int:
    return ctx.settings.session_start.max_tokens * CHARS_PER_TOKEN


def _context(text: str) -> dict[str, Any]:
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": text}}


def new_text(tool_input: Mapping[str, Any], max_bytes: int) -> str:
    """The new text the tool is writing, up to max_bytes."""
    parts = [v for k in NEW_TEXT_FIELDS if isinstance(v := tool_input.get(k), str)]
    edits = tool_input.get("edits")
    if isinstance(edits, list):
        parts += [e["new_string"] for e in edits if isinstance(e, dict) and "new_string" in e]
    return "\n".join(str(p) for p in parts)[:max_bytes]
