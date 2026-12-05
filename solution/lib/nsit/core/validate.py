"""Building entries from parsed TOML, and checking them.

Bad data is never raised: every check returns Problems. An entry with any error is not built
(the caller skips it and reports why); warnings leave the entry usable.
"""

from __future__ import annotations

import datetime as dt
import re
from collections import Counter
from enum import Enum
from typing import Any, Callable, Mapping, Sequence, TypeVar

from nsit.core.model import (
    Entry,
    Expiry,
    ExpiryKind,
    Kind,
    Rejected,
    Scope,
    Strength,
    Trigger,
    TriggerKind,
)
from nsit.core.problems import Problem, Severity
from nsit.core.settings import Settings

ID_PATTERN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
EMAIL_PATTERN = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")
MISSING_TIME = dt.datetime(1970, 1, 1, tzinfo=dt.timezone.utc)

KNOWN_FIELDS = frozenset(
    {
        "id",
        "text",
        "why",
        "said_by",
        "recorded_by",
        "when_utc",
        "source",
        "scope",
        "anchors",
        "trigger",
        "strength",
        "check",
        "expires",
        "rejected",
        "flips",
    }
)
SCOPE_FIELDS = frozenset({"paths", "content", "task", "committed_only"})
REJECTED_FIELDS = frozenset({"text", "when_utc", "why", "by"})

E = TypeVar("E", bound=Enum)


class _Reader:
    """Reads typed fields from one TOML table, recording a Problem for every bad or missing one."""

    def __init__(self, raw: Mapping[str, Any], where: str, problems: list[Problem]) -> None:
        self.raw = raw
        self.where = where
        self.problems = problems

    def error(self, key: str, message: str) -> None:
        self.problems.append(Problem(self.where, key, message))

    def warn(self, key: str, message: str) -> None:
        self.problems.append(Problem(self.where, key, message, Severity.WARNING))

    def text(self, key: str, max_chars: int | None = None) -> str:
        """A required, non-empty string. Returns "" when it is missing or bad."""
        if key not in self.raw:
            self.error(key, "is required")
            return ""
        return self.optional_text(key, max_chars) or ""

    def optional_text(self, key: str, max_chars: int | None = None) -> str | None:
        value = self.raw.get(key)
        if value is None:
            return None
        if not isinstance(value, str) or not value.strip():
            self.error(key, "must be a non-empty string")
            return None
        if max_chars is not None and len(value) > max_chars:
            self.error(key, f"is {len(value)} characters; the limit is {max_chars}")
        return value

    def name(self, key: str, max_chars: int) -> str:
        value = self.text(key, max_chars)
        if EMAIL_PATTERN.search(value):
            self.error(key, "looks like an email address; store the person's name only")
        return value

    def utc(self, key: str) -> dt.datetime:
        """A required timestamp in UTC (a TOML datetime ending in Z)."""
        if key not in self.raw:
            self.error(key, "is required")
            return MISSING_TIME
        return utc_value(self.raw[key], lambda message: self.error(key, message))

    def strings(self, key: str) -> tuple[str, ...]:
        value = self.raw.get(key, [])
        if not isinstance(value, list) or not all(isinstance(v, str) and v for v in value):
            self.error(key, "must be a list of non-empty strings")
            return ()
        return tuple(value)

    def flag(self, key: str) -> bool:
        value = self.raw.get(key, False)
        if not isinstance(value, bool):
            self.error(key, "must be true or false")
            return False
        return value

    def table(self, key: str) -> Mapping[str, Any] | None:
        value = self.raw.get(key)
        if value is None:
            return None
        if not isinstance(value, dict):
            self.error(key, "must be a table")
            return None
        return value

    def choice(self, key: str, enum: type[E], default: E) -> E:
        value = self.raw.get(key, default.value)
        try:
            return enum(value)
        except ValueError:
            allowed = ", ".join(e.value for e in enum)
            self.error(key, f"must be one of: {allowed}")
            return default

    def count(self, key: str) -> int:
        value = self.raw.get(key, 0)
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            self.error(key, "must be a whole number, 0 or more")
            return 0
        return value

    def regex(self, key: str, pattern: str | None) -> None:
        if pattern is None:
            return
        try:
            re.compile(pattern)
        except re.error as exc:
            self.error(key, f"is not a valid regular expression ({exc})")


def utc_value(value: object, error: Callable[[str], None]) -> dt.datetime:
    """Accept only an aware datetime at offset zero; report anything else through `error`."""
    if not isinstance(value, dt.datetime):
        error("must be a date and time in UTC, e.g. 2026-12-04T12:13:37Z")
        return MISSING_TIME
    if value.tzinfo is None or value.utcoffset() != dt.timedelta(0):
        error("must be in UTC, ending in Z (no local time, no other offset)")
        return MISSING_TIME
    return value


def parse_entry(
    kind: Kind, raw: Mapping[str, Any], settings: Settings
) -> tuple[Entry | None, list[Problem]]:
    """Build an Entry from one `[[entry]]` table. Returns None when there is any error."""
    problems: list[Problem] = []
    raw_id = raw.get("id")
    r = _Reader(raw, raw_id if isinstance(raw_id, str) and raw_id else "(no id)", problems)
    limits = settings.limits

    entry_id = r.text("id", limits.id_max_chars)
    if entry_id and not ID_PATTERN.fullmatch(entry_id):
        r.error("id", "must be lowercase words joined by hyphens, e.g. style-brace-placement")

    entry = Entry(
        kind=kind,
        id=entry_id,
        text=r.text("text", limits.text_max_chars),
        why=r.text("why", limits.why_max_chars),
        said_by=r.name("said_by", limits.name_max_chars),
        recorded_by=r.name("recorded_by", limits.name_max_chars),
        when_utc=r.utc("when_utc"),
        source=r.text("source", limits.source_max_chars),
        scope=_scope(r),
        anchors=r.strings("anchors"),
        trigger=_trigger(r),
        strength=r.choice("strength", Strength, Strength.REMIND),
        check=r.optional_text("check"),
        expires=_expiry(r),
        rejected=_rejected(r, settings),
        flips=r.count("flips"),
        extra={k: v for k, v in raw.items() if k not in KNOWN_FIELDS},
    )
    for key in entry.extra:
        r.warn(key, "is not a known field; it is kept but not used")
    if not _has_errors(problems):
        _kind_rules(entry, r)
        _strength_rules(entry, r)
    return (None if _has_errors(problems) else entry), problems


def check_kind(kind: Kind, entries: Sequence[Entry], settings: Settings) -> list[Problem]:
    """Checks across the entries of one kind: duplicate ids and the budget."""
    problems = [
        Problem(entry_id, "id", f"appears {n} times in {kind.file_name}")
        for entry_id, n in Counter(e.id for e in entries).items()
        if n > 1
    ]
    budget: int = getattr(settings.budgets, kind.value)
    if len(entries) > budget:
        problems.append(
            Problem(
                kind.file_name,
                "",
                f"holds {len(entries)} entries; the budget is {budget}. "
                "Merge or retire some before adding more.",
                Severity.WARNING,
            )
        )
    return problems


def _has_errors(problems: Sequence[Problem]) -> bool:
    return any(p.severity is Severity.ERROR for p in problems)


def _scope(r: _Reader) -> Scope:
    table = r.table("scope")
    if table is None:
        return Scope()
    for key in table.keys() - SCOPE_FIELDS:
        r.error(f"scope.{key}", "is not a scope field (paths, content, task, committed_only)")
    sub = _Reader(table, r.where, r.problems)
    scope = Scope(
        paths=sub.strings("paths"),
        content=sub.optional_text("content"),
        task=sub.optional_text("task"),
        committed_only=sub.flag("committed_only"),
    )
    sub.regex("content", scope.content)
    if scope.committed_only and not scope.paths:
        r.error("scope.committed_only", "narrows `paths` to committed files, so it needs paths")
    return scope


def _single(r: _Reader, key: str, enum: type[E]) -> tuple[E, Any] | None:
    """A table with exactly one key, which must be one of `enum`'s values."""
    table = r.table(key)
    if table is None:
        return None
    allowed = ", ".join(e.value for e in enum)
    if len(table) != 1:
        r.error(key, f"must have exactly one of: {allowed}")
        return None
    ((name, value),) = table.items()
    try:
        return enum(name), value
    except ValueError:
        r.error(key, f"must have exactly one of: {allowed}")
        return None


def _trigger(r: _Reader) -> Trigger | None:
    found = _single(r, "trigger", TriggerKind)
    if found is None:
        return None
    kind, pattern = found
    if not isinstance(pattern, str) or not pattern:
        r.error(f"trigger.{kind.value}", "must be a non-empty string")
        return None
    if kind is not TriggerKind.PATH_GLOB:
        r.regex(f"trigger.{kind.value}", pattern)
    return Trigger(kind, pattern)


def _expiry(r: _Reader) -> Expiry | None:
    found = _single(r, "expires", ExpiryKind)
    if found is None:
        return None
    kind, value = found
    key = f"expires.{kind.value}"
    if kind is ExpiryKind.DATE_AFTER:
        return Expiry(kind, utc_value(value, lambda message: r.error(key, message)))
    if kind is ExpiryKind.FILE_CONTAINS:
        sub = _Reader(value if isinstance(value, dict) else {}, r.where, r.problems)
        path, text = sub.text("path"), sub.text("text")
        return Expiry(kind, text, path)
    if not isinstance(value, str) or not value:
        r.error(key, "must be a non-empty string")
        return None
    return Expiry(kind, value)


def _rejected(r: _Reader, settings: Settings) -> tuple[Rejected, ...]:
    value = r.raw.get("rejected", [])
    if not isinstance(value, list) or not all(isinstance(v, dict) for v in value):
        r.error("rejected", "must be a list of tables")
        return ()
    result = []
    for i, item in enumerate(value):
        sub = _Reader(item, f"{r.where}.rejected[{i}]", r.problems)
        for key in item.keys() - REJECTED_FIELDS:
            sub.error(key, "is not a field of a rejected position (text, when_utc, why, by)")
        result.append(
            Rejected(
                text=sub.text("text", settings.limits.text_max_chars),
                when_utc=sub.utc("when_utc"),
                why=sub.text("why", settings.limits.why_max_chars),
                by=sub.name("by", settings.limits.name_max_chars),
            )
        )
    return tuple(result)


def _kind_rules(entry: Entry, r: _Reader) -> None:
    """The rule each kind adds (docs/design-notes.md, "Kinds")."""
    if entry.kind is Kind.PRINCIPLE and not (entry.scope.is_empty and entry.trigger is None):
        r.error("scope", "a principle applies everywhere, so it has no scope or trigger")
    if entry.kind is Kind.CONVENTION and entry.scope.is_empty:
        r.error("scope", "a convention must say where it applies")
    if entry.kind is Kind.GOTCHA and entry.scope.is_empty and entry.trigger is None:
        r.error("scope", "a gotcha must have a scope or a trigger")
    if entry.kind is Kind.CONSTRAINT and entry.expires is None:
        r.error("expires", "a constraint must say when it ends")
    if entry.kind is Kind.DECISION and not entry.rejected:
        r.warn("rejected", "a decision is clearer with the alternatives it rejected")


CHECKS_DIR = ".memory/checks"


# Letters, digits, dot, dash and underscore only: the path goes into a command the person pastes
# into their own terminal (trust_command.command_for), so no shell character may reach it.
CHECK_PATH_PART = re.compile(r"[A-Za-z0-9._-]+")


def is_check_path(path: str) -> bool:
    """A check is a .py file inside .memory/checks/, named repo-relative, never leaving it, with
    plain characters only."""
    parts = path.split("/")
    return (
        path.startswith(f"{CHECKS_DIR}/")
        and path.endswith(".py")
        and ".." not in parts
        and all(CHECK_PATH_PART.fullmatch(p) for p in parts)
    )


def _strength_rules(entry: Entry, r: _Reader) -> None:
    if entry.strength is Strength.CHECK and entry.check is None:
        r.error("check", "strength = check needs a check script")
    if entry.check is not None and not is_check_path(entry.check):
        r.error(
            "check",
            f"must be a Python script in {CHECKS_DIR}/, like {CHECKS_DIR}/<id>.py, named with "
            "letters, digits, '.', '-' and '_' only",
        )
    if entry.check is not None and entry.strength is not Strength.CHECK:
        r.warn("check", "has a check command, but strength is not check, so it never runs")
    can_match = entry.trigger is not None or entry.scope.paths or entry.scope.content
    if entry.strength is Strength.BLOCK and not can_match:
        r.error("strength", "a block needs a trigger, paths or a content regex to match on")
