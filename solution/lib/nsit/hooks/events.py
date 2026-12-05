"""One handler per hook event. Each takes the HookContext and returns the JSON answer as a dict.

The recall feature fills them in step by step (docs/plan.md). An event without its own handler yet
answers `{}`, which Claude Code reads as "nothing to add".
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Callable, Dict

from nsit.hooks import (
    bash_writes,
    capture,
    checks,
    failures,
    pre_tool_use,
    session_start,
    stop,
    turns,
)

if TYPE_CHECKING:
    from nsit.hooks.runner import HookContext

# `mem hook <event>` name -> the Claude Code event it answers.
EVENTS = {
    "session-start": "SessionStart",
    "user-prompt-submit": "UserPromptSubmit",
    "pre-tool-use": "PreToolUse",
    "post-tool-use": "PostToolUse",
    "post-tool-use-failure": "PostToolUseFailure",
    "stop": "Stop",
    "pre-compact": "PreCompact",
}


def nothing(ctx: HookContext) -> dict[str, Any]:
    return {}


def post_tool_use_failure(ctx: HookContext) -> dict[str, Any]:
    """A failed call counts towards the turn too; Bash failures are recorded for the sweep."""
    turns.count_call(ctx)
    return _with_bash_writes(ctx, failures.post_tool_use_failure(ctx))


def post_tool_use(ctx: HookContext) -> dict[str, Any]:
    """Bash: note what worked after a failure. Edits: run the matching checks. Both: count the
    call for the gotcha sweep."""
    turns.count_call(ctx)
    if ctx.payload.get("tool_name") == "Bash":
        return _with_bash_writes(ctx, failures.post_tool_use(ctx))
    failures.after_edit(ctx)
    return checks.after_edit(ctx)


def _with_bash_writes(ctx: HookContext, answer: dict[str, Any]) -> dict[str, Any]:
    """Add what bash_writes has to say about the files a Bash command changed."""
    tool_input = ctx.payload.get("tool_input")
    command = tool_input.get("command") if isinstance(tool_input, dict) else None
    if ctx.payload.get("tool_name") != "Bash" or not isinstance(command, str):
        return answer
    extra = bash_writes.after(ctx, command)
    merged = {**answer, **{k: v for k, v in extra.items() if k != "systemMessage"}}
    notices = [n for n in (answer.get("systemMessage"), extra.get("systemMessage")) if n]
    if notices:
        merged["systemMessage"] = "\n".join(notices)
    return merged


Handler = Callable[["HookContext"], Dict[str, Any]]  # a runtime alias: 3.8 needs typing.Dict
HANDLERS: dict[str, Handler] = {
    **dict.fromkeys(EVENTS, nothing),
    "session-start": session_start.handle,
    "pre-tool-use": pre_tool_use.handle,
    "user-prompt-submit": capture.user_prompt_submit,
    "stop": stop.handle,
    "post-tool-use": post_tool_use,
    "post-tool-use-failure": post_tool_use_failure,
    "pre-compact": failures.pre_compact,
}
