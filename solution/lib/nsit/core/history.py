"""Replacing a rule keeps a short history (docs/design-notes.md, "Replacing a rule").

An id names a topic, not a statement. When `mem replace` changes a rule's text, the old text
joins the entry's `rejected` list (positions that are currently *not* the rule) and `flips`
goes up by one. The list isn't a chain:
- each position appears at most once, and the newest reason wins;
- a position that becomes the rule again leaves the list.
So the list grows with the number of distinct alternatives, never with the number of changes,
and a high `flips` count shows a contested topic.

A merge (`mem replace --merged-from`) or a widening (`--widened`: the new text still says all the
old one did, and more, or fixes a detail that was wrong from the start, such as an example) is
not a change of mind: see `merged` and `widened`. A widening also keeps the stored `source`.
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


def merged(old: Entry, new: Entry, absorbed: Iterable[Entry]) -> Entry:
    """`new` as it should be stored when it replaces `old` by taking in the `absorbed` rules
    (none, for a widening).

    A merge widens the rule; it doesn't reverse it. So the old text is not a rejected position
    and `flips` doesn't go up. What each absorbed rule had set aside still holds, so its
    positions and flips carry over."""
    taken = list(absorbed)
    positions = list(old.rejected)
    for rule in taken:
        positions = _put(positions, rule.rejected)
    positions = _put(positions, new.rejected)
    kept = tuple(p for p in positions if not same_position(p.text, new.text))
    flips = old.flips + sum(rule.flips for rule in taken)
    return dataclasses.replace(new, rejected=kept, flips=flips)


def merged_said_by(new: Entry, absorbed: Iterable[Entry], max_chars: int) -> str:
    """Who said the merged rule: `new.said_by`, with the name of each absorbed rule's author it
    doesn't already name added after a comma. A merge keeps what each rule said, so it keeps who
    said it too (docs/trials/python-loop-4.md, Bug 1). Unchanged if the names wouldn't fit."""
    names = [new.said_by]
    for rule in absorbed:
        if not named(rule.said_by) <= named(", ".join(names)):
            names.append(rule.said_by)
    joined = ", ".join(names)
    return joined if len(joined) <= max_chars else new.said_by


def named(said_by: str) -> set[str]:
    """The people a `said_by` names, compared without case: "Ann, Bo and Cy" names three."""
    parts = said_by.replace("&", ",").replace(" and ", ",").split(",")
    return {p.strip().casefold() for p in parts if p.strip()}


def widened(old: Entry, new: Entry) -> Entry:
    """`new` as it should be stored when it widens or corrects `old` (`mem replace --widened`):
    a merge of nothing, keeping `old.source`. The rule's position stands, so what the person said
    when it was agreed stands too; a new `source` there usually describes a change of mind
    instead (docs/trials/node-loop-3.md, Bug 1)."""
    return dataclasses.replace(merged(old, new, ()), source=old.source)


def look_alikes(old: Entry, new: Entry, limits: Similar) -> list[Rejected]:
    """Positions set aside before this change and still listed, that share most of their words
    with the new rule: it may bring one back in other words. That is a question of meaning, so
    `mem` only lists them for Claude to judge.

    None when the text is unchanged (a rename, a new `why` or scope): the rule already stood
    beside those positions, so it brings nothing back (docs/trials/java-loop-8.md, Bug 1)."""
    if same_position(old.text, new.text):
        return []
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
