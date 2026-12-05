"""Soft capture: noticing rules stated in passing (docs/design-notes.md, "Trigger model").

- UserPromptSubmit: a cheap keyword filter on the person's message ("never", "always",
  "because", ...). On a hit, Claude gets a one-line nudge, and the turn is flagged.
- Stop (stop.py): if the turn is flagged, Claude is asked once, before finishing, whether a rule
  was stated that is worth proposing.
- Writing to the memory during the turn (`mem add`, `replace`, `forget`) clears the flag: Claude
  has already dealt with it. Reading it (`mem show`, `list`, ...) doesn't: Claude often reads a
  rule before it has looked at the person's new one.
- A slash command's name is not the person's words (`/never-say-it-twice:mem-haiku` holds
  "never"), so only its arguments are checked.

The person's words are never stored: the flag holds only which keywords matched.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any

from nsit.core import match, texts
from nsit.core.secrets import Scanner
from nsit.io import session

if TYPE_CHECKING:
    from nsit.hooks.runner import HookContext

MEM_COMMAND = re.compile(r"(?:^|[;&|(]\s*)mem\b")
MEM_WRITE = re.compile(r"(?:^|[;&|(]\s*)mem\s+(?:add|replace|forget)\b")
# The name of a slash command at the start of the message (`/mem-haiku`, `/plugin:skill`).
SLASH_COMMAND = re.compile(r"^\s*/[\w:.-]+(?=\s|$)")


def user_prompt_submit(ctx: HookContext) -> dict[str, Any]:
    prompt = ctx.payload.get("prompt")
    if not isinstance(prompt, str) or ctx.session is None:
        return {}
    _note_written_commands(ctx, prompt)
    words = match.capture_words(SLASH_COMMAND.sub("", prompt), ctx.settings.capture.keywords)
    if not words:
        return {}
    ctx.session.put(session.CAPTURE, words)
    return {
        "hookSpecificOutput": {
            "hookEventName": "UserPromptSubmit",
            "additionalContext": texts.capture_nudge(words),
        }
    }


def mem_ran(ctx: HookContext) -> None:
    """Clear the flag when Claude writes to the memory itself: it has been dealt with."""
    if ctx.session is not None:
        ctx.session.take(session.CAPTURE)


def _note_written_commands(ctx: HookContext, prompt: str) -> None:
    """Keep this turn's commands the person wrote out, as hashes (enforce.command_breaks: a rule's
    command the person asked for in so many words isn't Claude breaking the rule)."""
    current = ctx.session
    if current is None:
        return
    scanner = Scanner(ctx.settings.secrets.extra_patterns)
    prints = match.written_commands(prompt, lambda command: not scanner.scan_text(command, ""))
    if prints:
        current.put(session.WRITTEN, prints)
    elif current.load().get(session.WRITTEN):
        current.take(session.WRITTEN)
