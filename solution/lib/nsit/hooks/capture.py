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

from nsit.core import match, shell, texts
from nsit.core.secrets import scanner
from nsit.io import session

if TYPE_CHECKING:
    from nsit.hooks.runner import HookContext

MEM_WRITES = frozenset({"add", "replace", "forget"})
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


def is_mem(part: str) -> bool:
    """Whether one command of a chain runs `mem` (not `mem-server`, not `echo mem`)."""
    return shell.program(part) == "mem"


def is_mem_write(part: str) -> bool:
    """Whether one command of a chain writes to the memory (`mem add`, `replace`, `forget`)."""
    words = shell.bare_command(part).split()
    return is_mem(part) and len(words) > 1 and words[1] in MEM_WRITES


def runs_mem(command: str) -> bool:
    """Whether any command of the chain runs `mem`."""
    return any(is_mem(p) for p in shell.parts(command))


def mem_may_set_exit(command: str) -> bool:
    """Whether a failed chain's exit code may be `mem`'s: a `mem` part ends the chain or is joined
    by `&&`, `||` or a pipe. After `;` or a new line the commands that follow decide it, so
    `mem list; make` failing is make's failure."""
    parts = shell.split(command).parts
    last = len(parts) - 1
    return any(
        is_mem(p.text) and (i == last or p.after not in (";", "\n")) for i, p in enumerate(parts)
    )


def only_mem(command: str) -> bool:
    """Whether every command of the chain runs `mem` (`cat x; mem list` also does other work)."""
    parts = shell.parts(command)
    return bool(parts) and all(is_mem(p) for p in parts)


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
    gate = scanner(ctx.settings.secrets.extra_patterns)
    prints = match.written_commands(prompt, lambda command: not gate.may_hold_secret(command))
    if prints:
        current.put(session.WRITTEN, prints)
    elif current.load().get(session.WRITTEN):
        current.take(session.WRITTEN)
