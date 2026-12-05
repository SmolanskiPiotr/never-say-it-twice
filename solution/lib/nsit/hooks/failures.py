"""Recording failed commands, and what succeeded after them in the same turn.

- PostToolUseFailure (Bash): a failure record (core/failures.py), unless the call was interrupted
  or was `mem` itself (its refusals are handled by the mem skill).
- PostToolUse (Bash): each successful command is noted after this turn's failures.
- PreCompact: plain-text compaction instructions naming the waiting failures, so the summary
  keeps what was learned about them. The records themselves live in the session file, which
  compaction doesn't touch.

The Stop sweep that asks Claude to judge them comes in failures/02. Nothing is shown here.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from nsit.core import failures, texts
from nsit.core.secrets import Scanner
from nsit.hooks import suspects
from nsit.hooks.capture import MEM_COMMAND
from nsit.io import clock, session

if TYPE_CHECKING:
    from nsit.hooks.runner import HookContext

INSTRUCTIONS = "instructions"  # PreCompact's answer: plain text, see runner.PLAIN_TEXT_EVENTS


def post_tool_use_failure(ctx: HookContext) -> dict[str, Any]:
    command = _bash_command(ctx)
    error = ctx.payload.get("error")
    current = ctx.session
    if command is None or not isinstance(error, str) or current is None:
        return {}
    if ctx.payload.get("is_interrupt") or MEM_COMMAND.search(command):
        return {}
    recorder = _recorder(ctx)
    new = recorder.record(command, error, _prompt_id(ctx), clock.now_utc())
    if new is not None:
        current.change(session.FAILURES, lambda old: recorder.added(old or [], new))
    return {}


def post_tool_use(ctx: HookContext) -> dict[str, Any]:
    command = _bash_command(ctx)
    current = ctx.session
    if command is None or current is None or MEM_COMMAND.search(command):
        return {}
    records = current.load().get(session.FAILURES) or []
    suspects.after_success(ctx, command, records)
    if not records:
        return {}  # nothing failed: skip the locked write
    recorder, prompt_id = _recorder(ctx), _prompt_id(ctx)
    current.change(session.FAILURES, lambda old: recorder.followed(old or [], prompt_id, command))
    return {}


def after_edit(ctx: HookContext) -> None:
    """A file was changed: this turn's failures can't be called intermittent by a rerun alone."""
    current = ctx.session
    if current is None or not current.load().get(session.FAILURES):
        return
    prompt_id = _prompt_id(ctx)
    current.change(session.FAILURES, lambda old: failures.Recorder.edited(old or [], prompt_id))


def pre_compact(ctx: HookContext) -> dict[str, Any]:
    current = ctx.session
    records = current.load().get(session.FAILURES) if current is not None else None
    if not records:
        return {}
    commands = [str(r.get("command")) for r in records if isinstance(r, dict)]
    return {INSTRUCTIONS: texts.compaction_note(commands)}


def _bash_command(ctx: HookContext) -> str | None:
    tool_input = ctx.payload.get("tool_input")
    if ctx.payload.get("tool_name") != "Bash" or not isinstance(tool_input, dict):
        return None
    command = tool_input.get("command")
    return command if isinstance(command, str) and command.strip() else None


def _prompt_id(ctx: HookContext) -> str | None:
    value = ctx.payload.get("prompt_id")
    return value if isinstance(value, str) else None


def _recorder(ctx: HookContext) -> failures.Recorder:
    return failures.Recorder(Scanner(ctx.settings.secrets.extra_patterns), ctx.settings.failures)
