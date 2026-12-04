"""When a rule stops applying: decided from facts the caller gathered (docs/architecture.md).

The four built-in conditions, all language-agnostic:
- `date_after`: the time is past the given UTC moment;
- `branch_merged`: the named branch is merged into the main line;
- `anchor_gone`: no tracked file holds the text any more (a class, a flag, a page name);
- `file_contains`: the file at `path` now holds `text` (e.g. a feature flag set to on).

Each gives a verdict: still active, expired, or unknown (git missing, a branch nobody has here).
Unknown is never treated as expired: a rule is only dropped on evidence.
Pure: the adapter (io/expiry_facts.py) runs git and reads files once at SessionStart, and this
module only looks the answers up.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Iterable, Mapping

from nsit.core.model import Entry, Expiry, ExpiryKind, TriggerKind


class State(str, Enum):
    ACTIVE = "active"
    EXPIRED = "expired"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class Needs:
    """What the facts must cover for these entries, so the adapter gathers nothing more."""

    branches: frozenset[str] = frozenset()
    anchors: frozenset[str] = frozenset()  # anchor_gone texts and the entries' own `anchors`
    files: frozenset[tuple[str, str]] = frozenset()  # (path, text) for file_contains
    globs: frozenset[str] = frozenset()  # path scopes and path_glob triggers, for staleness
    contents: frozenset[str] = frozenset()  # content scopes and content_regex triggers


@dataclass(frozen=True)
class Facts:
    """The answers. A missing key means "couldn't tell", which gives an UNKNOWN verdict."""

    now_utc: datetime
    merged: Mapping[str, bool] = field(default_factory=dict)  # branch -> merged into main line
    present: Mapping[str, bool] = field(default_factory=dict)  # anchor -> in a tracked file
    contains: Mapping[tuple[str, str], bool] = field(default_factory=dict)  # (path, text) -> held
    globs_matched: Mapping[str, bool] = field(default_factory=dict)  # glob -> any tracked file
    contents_matched: Mapping[str, bool] = field(default_factory=dict)  # regex -> any file's text


def needs(entries: Iterable[Entry]) -> Needs:
    branches: set[str] = set()
    anchors: set[str] = set()
    files: set[tuple[str, str]] = set()
    globs: set[str] = set()
    contents: set[str] = set()
    for entry in entries:
        anchors.update(entry.anchors)
        globs.update(entry.scope.paths)
        if entry.scope.content is not None:
            contents.add(entry.scope.content)
        if entry.trigger is not None and entry.trigger.kind is TriggerKind.PATH_GLOB:
            globs.add(entry.trigger.pattern)
        if entry.trigger is not None and entry.trigger.kind is TriggerKind.CONTENT_REGEX:
            contents.add(entry.trigger.pattern)
        expires = entry.expires
        if expires is None:
            continue
        if expires.kind is ExpiryKind.BRANCH_MERGED:
            branches.add(str(expires.value))
        elif expires.kind is ExpiryKind.ANCHOR_GONE:
            anchors.add(str(expires.value))
        elif expires.kind is ExpiryKind.FILE_CONTAINS and expires.path:
            files.add((expires.path, str(expires.value)))
    return Needs(
        frozenset(branches),
        frozenset(anchors),
        frozenset(files),
        frozenset(globs),
        frozenset(contents),
    )


def verdict(entry: Entry, facts: Facts) -> State:
    """Whether the entry's `expires` condition has been met."""
    if entry.expires is None:
        return State.ACTIVE
    met = _met(entry.expires, facts)
    if met is None:
        return State.UNKNOWN
    return State.EXPIRED if met else State.ACTIVE


def _met(expires: Expiry, facts: Facts) -> bool | None:
    """True, False, or None when the facts can't tell."""
    value = expires.value
    if expires.kind is ExpiryKind.DATE_AFTER:
        return facts.now_utc > value if isinstance(value, datetime) else None
    if expires.kind is ExpiryKind.BRANCH_MERGED:
        return facts.merged.get(str(value))
    if expires.kind is ExpiryKind.ANCHOR_GONE:
        found = facts.present.get(str(value))
        return None if found is None else not found
    return facts.contains.get((expires.path, str(value))) if expires.path else None


def named_in_merge(branch: str, subjects: Iterable[str]) -> bool:
    """Whether a merge commit subject names the branch, for branches deleted after merging.

    Matches git's and the hosting sites' default subjects ("Merge branch 'redesign'",
    "Merge pull request #12 from ann/redesign"), never a longer name (`redesign-2`).
    """
    pattern = re.compile(rf"(?:^|[\s'\"/]){re.escape(branch)}(?:$|[\s'\":])")
    return any(pattern.search(s) for s in subjects)


@dataclass(frozen=True)
class Stale:
    """Something an entry points at that matches nothing in the repo any more."""

    what: str  # "anchor", "paths" or "content"
    value: str


def stale(entry: Entry, facts: Facts) -> list[Stale]:
    """What the entry points at that the facts say is gone. Unknown is never stale."""
    globs = [*entry.scope.paths]
    contents = [entry.scope.content] if entry.scope.content is not None else []
    if entry.trigger is not None and entry.trigger.kind is TriggerKind.PATH_GLOB:
        globs.append(entry.trigger.pattern)
    if entry.trigger is not None and entry.trigger.kind is TriggerKind.CONTENT_REGEX:
        contents.append(entry.trigger.pattern)
    return (
        [Stale("anchor", a) for a in entry.anchors if facts.present.get(a) is False]
        + [Stale("paths", g) for g in globs if facts.globs_matched.get(g) is False]
        + [Stale("content", c) for c in contents if facts.contents_matched.get(c) is False]
    )
