"""Counting this turn's tool calls, for the gotcha sweep levels (settings `[gotchas] sweep`).

Only the calls the PostToolUse hooks already see are counted: Bash, Edit, Write, MultiEdit (done
or failed), apart from a call that only runs `mem` (recording an agreed rule is not work that can
teach one; a chain that also does other work, `cat x; mem list`, counts).
A count, never a file-type rule, so the levels mean the same in any language. At the
default level (`failures`) nothing is counted, so nothing is written.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from nsit.core.settings import SWEEP_ALL_TURNS, SWEEP_FAILURES, SWEEP_LONG_TURNS, Gotchas
from nsit.hooks.capture import only_mem
from nsit.io import session

if TYPE_CHECKING:
    from nsit.hooks.runner import HookContext


def count_call(ctx: HookContext) -> None:
    current = ctx.session
    if current is None or ctx.settings.gotchas.sweep == SWEEP_FAILURES:
        return
    tool_input = ctx.payload.get("tool_input")
    command = tool_input.get("command") if isinstance(tool_input, dict) else None
    if isinstance(command, str) and only_mem(command):
        return
    current.change(session.TOOL_CALLS, lambda old: (old if isinstance(old, int) else 0) + 1)


def wants_gotcha_question(limits: Gotchas, calls: int) -> bool:
    """Whether a turn with this many counted calls gets the gotcha question at Stop."""
    if limits.sweep == SWEEP_ALL_TURNS:
        return calls >= 1
    if limits.sweep == SWEEP_LONG_TURNS:
        return calls >= limits.long_turn_tool_calls
    return False


def taken(ctx: HookContext) -> int:
    """This turn's count, removed so the next turn starts from 0. 0 at the `failures` level."""
    current = ctx.session
    if current is None or ctx.settings.gotchas.sweep == SWEEP_FAILURES:
        return 0
    calls = current.take(session.TOOL_CALLS)
    return calls if isinstance(calls, int) else 0
