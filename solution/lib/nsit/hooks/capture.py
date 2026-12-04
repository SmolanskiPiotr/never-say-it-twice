"""Soft capture: noticing rules stated in passing (docs/design-notes.md, "Trigger model").

- UserPromptSubmit: a cheap keyword filter on the person's message ("never", "always",
  "because", ...). On a hit, Claude gets a one-line nudge, and the turn is flagged.
- Stop: if the turn is flagged, Claude is asked once, before finishing, whether a rule was stated
  that is worth proposing. `stop_hook_active` (Claude Code's own loop guard) and taking the flag
  make sure this happens at most once per turn.
- Running `mem` during the turn clears the flag: Claude has already dealt with the memory.

The person's words are never stored: the flag holds only which keywords matched.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any

from nsit.core import match, texts
from nsit.io import session

if TYPE_CHECKING:
    from nsit.hooks.runner import HookContext

MEM_COMMAND = re.compile(r"(?:^|[;&|(]\s*)mem\b")


def user_prompt_submit(ctx: HookContext) -> dict[str, Any]:
    prompt = ctx.payload.get("prompt")
    if not isinstance(prompt, str) or ctx.state_dir is None:
        return {}
    words = match.capture_words(prompt, ctx.settings.capture.keywords)
    if not words:
        return {}
    session.put(
        ctx.state_dir, ctx.session_id, session.CAPTURE, words, ctx.settings.state.lock_timeout_s
    )
    return {
        "hookSpecificOutput": {
            "hookEventName": "UserPromptSubmit",
            "additionalContext": texts.capture_nudge(words),
        }
    }


def stop(ctx: HookContext) -> dict[str, Any]:
    if ctx.payload.get("stop_hook_active") or ctx.state_dir is None:
        return {}
    words = session.take(
        ctx.state_dir, ctx.session_id, session.CAPTURE, ctx.settings.state.lock_timeout_s
    )
    if not words:
        return {}
    return {"decision": "block", "reason": texts.capture_sweep(words)}


def mem_ran(ctx: HookContext, command: str) -> None:
    """Clear the flag when Claude runs `mem` itself: the memory has been dealt with."""
    if ctx.state_dir is not None and MEM_COMMAND.search(command):
        session.take(
            ctx.state_dir, ctx.session_id, session.CAPTURE, ctx.settings.state.lock_timeout_s
        )
