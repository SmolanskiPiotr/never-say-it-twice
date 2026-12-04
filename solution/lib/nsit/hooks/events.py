"""One handler per hook event. Each takes the HookContext and returns the JSON answer as a dict.

The recall feature fills them in step by step (docs/plan.md). An event without its own handler yet
answers `{}`, which Claude Code reads as "nothing to add".
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Callable, Dict

from nsit.hooks import capture, failures, pre_tool_use, session_start, stop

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


Handler = Callable[["HookContext"], Dict[str, Any]]  # a runtime alias: 3.8 needs typing.Dict
HANDLERS: dict[str, Handler] = {
    **dict.fromkeys(EVENTS, nothing),
    "session-start": session_start.handle,
    "pre-tool-use": pre_tool_use.handle,
    "user-prompt-submit": capture.user_prompt_submit,
    "stop": stop.handle,
    "post-tool-use": failures.post_tool_use,
    "post-tool-use-failure": failures.post_tool_use_failure,
    "pre-compact": failures.pre_compact,
}
