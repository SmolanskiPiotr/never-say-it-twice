"""Replacing a rule keeps a short history (docs/design-notes.md, "Replacing a rule").

An id names a topic, not a statement. When `mem replace` changes a rule's text, the old text
joins the entry's `rejected` list (positions that are currently *not* the rule) and `flips`
goes up by one. The list isn't a chain:
- each position appears at most once, and the newest reason wins;
- a position that becomes the rule again leaves the list.
So the list grows with the number of distinct alternatives, never with the number of changes,
and a high `flips` count shows a contested topic.
"""

from __future__ import annotations

import dataclasses
from typing import Iterable

from nsit.core.model import Entry, Rejected
from nsit.core.settings import Similar
from nsit.core.similar import overlap_percent


def same_position(a: str, b: str) -> bool:
    """Whether two rule texts say the same thing, ignoring spacing, case and a final full stop."""
    return _key(a) == _key(b)


def superseded(old: Entry, new: Entry) -> Entry:
    """`new` as it should be stored when it replaces `old` under the same id."""
    changed = not same_position(old.text, new.text)
    positions = list(old.rejected)
    if changed:
        # Why the old text was set aside: the new rule's reason, unless one was given for it.
        positions = _put(positions, [Rejected(old.text, new.when_utc, new.why, new.said_by)])
    positions = _put(positions, new.rejected)
    kept = tuple(p for p in positions if not same_position(p.text, new.text))
    return dataclasses.replace(new, rejected=kept, flips=old.flips + (1 if changed else 0))


def look_alikes(old: Entry, new: Entry, limits: Similar) -> list[Rejected]:
    """Positions set aside before this change and still listed, that share most of their words
    with the new rule: it may bring one back in other words. That is a question of meaning, so
    `mem` only lists them for Claude to judge."""
    found = []
    for position in new.rejected:
        if not any(same_position(position.text, p.text) for p in old.rejected):
            continue
        shared, percent = overlap_percent(new.text, position.text)
        if shared >= limits.min_shared_words and percent >= limits.min_overlap_percent:
            found.append(position)
    return found


def _put(positions: list[Rejected], newer: Iterable[Rejected]) -> list[Rejected]:
    """Add each newer position, replacing one that says the same thing where it stood."""
    result = list(positions)
    for item in newer:
        at = next((i for i, p in enumerate(result) if same_position(p.text, item.text)), None)
        if at is None:
            result.append(item)
        else:
            result[at] = item
    return result


def _key(text: str) -> str:
    return " ".join(text.split()).casefold().rstrip(".")
