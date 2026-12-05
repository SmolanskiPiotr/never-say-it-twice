"""The memory's data model (docs/design-notes.md, "Schema"). Immutable values, no behaviour.

An entry's id names a *topic* ("style-brace-placement"), not a statement: replacing a rule edits the
entry in place under the same id. Building entries from TOML, and checking them, is in validate.py.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Mapping


class Kind(str, Enum):
    """What sort of rule an entry is. The kind is the file: `.memory/gotchas.toml` and so on."""

    PRINCIPLE = "principle"
    DECISION = "decision"
    CONVENTION = "convention"
    GOTCHA = "gotcha"
    TOOLING = "tooling"
    CONSTRAINT = "constraint"

    @property
    def file_name(self) -> str:
        # "tooling" is uncountable, so its file is tooling.toml (docs/design-notes.md, "Kinds").
        return "tooling.toml" if self is Kind.TOOLING else f"{self.value}s.toml"


class Strength(str, Enum):
    NOTE = "note"  # shown when it matches, nothing more
    REMIND = "remind"  # the default: shown when it matches, counted when broken
    CHECK = "check"  # backed by a check command
    BLOCK = "block"  # the matching tool call is denied


class TriggerKind(str, Enum):
    PATH_GLOB = "path_glob"
    CONTENT_REGEX = "content_regex"
    COMMAND_REGEX = "command_regex"


class ExpiryKind(str, Enum):
    DATE_AFTER = "date_after"
    BRANCH_MERGED = "branch_merged"
    ANCHOR_GONE = "anchor_gone"
    FILE_CONTAINS = "file_contains"


@dataclass(frozen=True)
class Scope:
    """Where a rule applies. Empty means everywhere (only principles may be unscoped)."""

    paths: tuple[str, ...] = ()
    content: str | None = None  # a regex over the text of the file being edited
    task: str | None = None  # in words, matched by Claude from the index
    # Only files already committed (in HEAD): "never edit an old migration" must not refuse a
    # new one (docs/trials/python-medium.md, Bug 1). New files are out of scope.
    committed_only: bool = False

    @property
    def is_empty(self) -> bool:
        return not self.paths and self.content is None and self.task is None


@dataclass(frozen=True)
class Trigger:
    kind: TriggerKind
    pattern: str


@dataclass(frozen=True)
class Expiry:
    """When the rule stops applying. `value` is a UTC timestamp for date_after, else text."""

    kind: ExpiryKind
    value: str | dt.datetime
    path: str | None = None  # only for file_contains: the file to look in


@dataclass(frozen=True)
class Rejected:
    """A position that is currently *not* the rule, with when and why it was set aside."""

    text: str
    when_utc: dt.datetime
    why: str
    by: str


@dataclass(frozen=True)
class Entry:
    kind: Kind
    id: str
    text: str
    why: str
    said_by: str
    recorded_by: str
    when_utc: dt.datetime
    source: str
    scope: Scope = field(default_factory=Scope)
    anchors: tuple[str, ...] = ()
    trigger: Trigger | None = None
    strength: Strength = Strength.REMIND
    check: str | None = None
    expires: Expiry | None = None
    rejected: tuple[Rejected, ...] = ()
    flips: int = 0
    # Fields this version doesn't know. Kept, so that rewriting an entry never loses them.
    extra: Mapping[str, Any] = field(default_factory=dict)

    # What the entry points at, from its scope and its trigger together. Matching, expiry and
    # the digest all ask these, so a new kind of trigger is added in one place.

    def path_globs(self) -> tuple[str, ...]:
        """The scope's paths, plus a path_glob trigger."""
        return self.scope.paths + self._trigger(TriggerKind.PATH_GLOB)

    def content_patterns(self) -> tuple[str, ...]:
        """The scope's content regex, plus a content_regex trigger."""
        content = (self.scope.content,) if self.scope.content is not None else ()
        return content + self._trigger(TriggerKind.CONTENT_REGEX)

    def command_pattern(self) -> str | None:
        """The command_regex trigger, if any."""
        found = self._trigger(TriggerKind.COMMAND_REGEX)
        return found[0] if found else None

    def _trigger(self, kind: TriggerKind) -> tuple[str, ...]:
        return (self.trigger.pattern,) if self.trigger and self.trigger.kind is kind else ()
