"""What to show, and when (docs/design-notes.md, "Keeping it lean"). Pure: data in, text out.

At session start Claude gets a short digest: every principle in full, and one index line for each
rule that applies to a *task* (or to no particular place), so Claude can pull the full rule with
`mem show <id>` when the task fits. Rules scoped to paths, file contents or commands are not in the
digest: hooks bring them in at the moment Claude touches those files or commands.
"""

from __future__ import annotations

from typing import Iterable, Sequence

from nsit.core.model import Entry, Kind
from nsit.core.settings import Settings

# A rough, conservative token estimate. A constant of the method, not a user limit: English text
# averages about four characters per token, and code-like text a little less.
CHARS_PER_TOKEN = 4

HEADER = (
    "never-say-it-twice: this project's memory (.memory/). These rules were agreed with the "
    "team; each says why. More rules come up by themselves when you touch the files or "
    "commands they are about.\n"
)
PRINCIPLES = "\nPrinciples (always apply):\n"
INDEX = (
    "\nRules for particular tasks. When a task fits one, read it in full first with "
    "`mem show <id>`:\n"
)
NOTICES = "\nNotices:\n"


def in_digest(entry: Entry) -> bool:
    """Index entries: task-scoped ones, and non-principles that apply to no particular place."""
    if entry.kind is Kind.PRINCIPLE:
        return False
    unplaced = entry.scope.is_empty and entry.trigger is None
    return entry.scope.task is not None or unplaced


def principle_line(entry: Entry) -> str:
    when = entry.when_utc.strftime("%Y-%m-%d")
    return f"- [{entry.id}] {entry.text} Why: {entry.why} ({entry.said_by}, {when})\n"


def index_line(entry: Entry, text_chars: int) -> str:
    text = entry.text if len(entry.text) <= text_chars else entry.text[: text_chars - 1] + "…"
    when = f" (when {entry.scope.task})" if entry.scope.task else ""
    return f"- [{entry.id}] {entry.kind.value}: {text}{when}\n"


def digest(entries: Iterable[Entry], notices: Sequence[str], settings: Settings) -> str:
    """The session-start text, within settings.session_start.max_tokens. "" if nothing to say."""
    entries = list(entries)
    principles = [e for e in entries if e.kind is Kind.PRINCIPLE]
    indexed = [e for e in entries if in_digest(e)]
    if not principles and not indexed and not notices:
        return ""
    budget = settings.session_start.max_tokens * CHARS_PER_TOKEN
    text = HEADER
    if principles:
        text += PRINCIPLES + "".join(principle_line(e) for e in principles)
    if notices:
        text += NOTICES + "".join(f"- {n}\n" for n in notices)
    if indexed:
        text += _index(indexed, budget - len(text), settings.session_start.index_line_chars)
    return text


def _index(entries: Sequence[Entry], room: int, text_chars: int) -> str:
    """As many index lines as fit in `room` characters, then a pointer to the rest."""
    lines = [index_line(e, text_chars) for e in entries]
    text = INDEX
    for shown, line in enumerate(lines):
        rest = len(lines) - shown
        more = f"- …and {rest} more: run `mem list` to see them all.\n"
        if len(text) + len(line) + len(more) > room:
            return text + more if len(text + more) <= room else ""
        text += line
    return text
