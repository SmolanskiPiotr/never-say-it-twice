"""Suspicions: intermittent failures, seen too few times to stop and investigate.

Each one is named by Claude (an id and a sentence), so one command can hold several (one flaky
test of many) and several commands can share one. Scored without dates
(docs/design-notes.md, "Suspicions"):
- new: the score starts at `flake_weight` (k);
- seen again (Claude's judgement, via `mem suspect`): +k;
- a clean run of a command matching its `command_regex`: -1 (pipelines never count);
- a session start, for one with no regex: -1;
- at 0 it is gone. No runs, no change: a lull in development ages nothing.
At `raise_at` Claude asks the person once (twice that after a "no"). The ledger holds at most
`kept`; when full, the lowest score goes. Pure: data in, data out.
"""

from __future__ import annotations

import dataclasses
import hashlib
import re
from dataclasses import dataclass
from typing import Any, Mapping, Sequence

from nsit.core.settings import Suspicions as Limits

PIPE = re.compile(r"(?<![|])[|](?![|])")  # `a | b`, not `a || b`
SEPARATORS = re.compile(r"&&|\|\||;|\n")  # the parts of a compound command
DISMISSED_FACTOR = 2  # after a "no", a suspicion must climb twice as high to be raised again


@dataclass(frozen=True)
class Suspicion:
    id: str
    text: str
    command_regex: str | None
    score: int
    flakes: int  # times seen
    runs: int  # times seen plus clean matching runs
    last_flake_utc: str
    dismissed: bool = False

    def matches(self, command: str) -> bool:
        """Whether the command, or one part of it (`ls && ./build.sh; echo $?`), matches."""
        if self.command_regex is None:
            return False
        parts = [command, *(p.strip() for p in SEPARATORS.split(command))]
        return any(re.search(self.command_regex, part) for part in parts)

    def to_json(self) -> dict[str, Any]:
        return dataclasses.asdict(self)


class Unreadable(ValueError):
    """A ledger file is damaged. It is reported whole, never half-read. `file` names it, once the
    io layer knows which file it was."""

    def __init__(self, reason: str, file: str = "") -> None:
        super().__init__(reason)
        self.file = file


def from_json(data: object) -> list[Suspicion]:
    if not isinstance(data, list):
        raise Unreadable("it is not a list of suspicions")
    ledger = []
    for number, item in enumerate(data, 1):
        try:
            ledger.append(_one(item))
        except (TypeError, ValueError, re.error) as exc:
            raise Unreadable(f"suspicion {number} is damaged ({exc})") from exc
    return ledger


def _one(item: object) -> Suspicion:
    if not isinstance(item, Mapping):
        raise TypeError("not a table")
    found = Suspicion(**item)
    for name in ("id", "text", "last_flake_utc"):
        if not isinstance(getattr(found, name), str):
            raise TypeError(f"{name} is not text")
    for name in ("score", "flakes", "runs"):
        value = getattr(found, name)
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            raise ValueError(f"{name} is not a whole number")
    if not isinstance(found.dismissed, bool):
        raise TypeError("dismissed is not true or false")
    if found.command_regex is not None:
        if not isinstance(found.command_regex, str):
            raise TypeError("command_regex is not text")
        re.compile(found.command_regex)
    return found


def is_pipeline(command: str) -> bool:
    """A pipe reports its last command's exit code, so its success says nothing."""
    return PIPE.search(command) is not None


@dataclass(frozen=True)
class Report:
    """What Claude says about one failure it judged intermittent."""

    id: str
    text: str
    command_regex: str | None = None


SAME_CODE_PREFIX = "same-code-"
SLUG = re.compile(r"[^a-z0-9]+")
SLUG_CHARS = 40
HASH_CHARS = 8  # of the full command's sha256: commands that slug alike stay apart
COMMAND_SHOWN = 80


def same_code_report(command: str) -> Report:
    """The sighting for a command that failed and then passed on the same code."""
    slug = SLUG.sub("-", command.lower()).strip("-")[:SLUG_CHARS].strip("-") or "command"
    digest = hashlib.sha256(command.encode("utf-8", "surrogateescape")).hexdigest()[:HASH_CHARS]
    return Report(
        f"{SAME_CODE_PREFIX}{slug}-{digest}",
        f"`{command[:COMMAND_SHOWN]}` failed and then passed on the same code (nothing changed "
        "in between).",
        "^" + re.escape(command),
    )


def seen(
    ledger: Sequence[Suspicion], report: Report, now_utc: str, limits: Limits
) -> tuple[list[Suspicion], Suspicion]:
    """Claude judged a failure to be this suspicion: a new one, or +k to the one with this id."""
    old = next((s for s in ledger if s.id == report.id), None)
    regex = report.command_regex
    if old is None:
        new = Suspicion(report.id, report.text, regex, limits.flake_weight, 1, 1, now_utc)
    else:
        new = dataclasses.replace(
            old,
            text=report.text,
            command_regex=regex if regex is not None else old.command_regex,
            score=old.score + limits.flake_weight,
            flakes=old.flakes + 1,
            runs=old.runs + 1,
            last_flake_utc=now_utc,
        )
    rest = [s for s in ledger if s.id != report.id]
    while len(rest) >= limits.kept:
        rest.remove(min(rest, key=lambda s: s.score))
    return [*rest, new], new


def clean_run(ledger: Sequence[Suspicion], command: str) -> list[Suspicion]:
    """A command that succeeded: -1 for each suspicion it matches. Pipelines don't count."""
    if is_pipeline(command):
        return list(ledger)
    return _kept(
        dataclasses.replace(s, score=s.score - 1, runs=s.runs + 1) if s.matches(command) else s
        for s in ledger
    )


def session_started(ledger: Sequence[Suspicion]) -> list[Suspicion]:
    """A new session: -1 for each suspicion no command can count down."""
    return _kept(
        dataclasses.replace(s, score=s.score - 1) if s.command_regex is None else s for s in ledger
    )


def due(ledger: Sequence[Suspicion], limits: Limits) -> Suspicion | None:
    """The highest suspicion over its threshold, or None."""
    over = [s for s in ledger if s.score >= _threshold(s, limits)]
    return max(over, key=lambda s: s.score) if over else None


def dismissed(ledger: Sequence[Suspicion], entry_id: str, limits: Limits) -> list[Suspicion]:
    """The person said "not now": back to k, and it must climb twice as high to come back."""
    return [
        dataclasses.replace(s, score=limits.flake_weight, dismissed=True) if s.id == entry_id else s
        for s in ledger
    ]


def dropped(ledger: Sequence[Suspicion], entry_id: str) -> list[Suspicion]:
    """Settled (it became a gotcha, or turned out to be nothing)."""
    return [s for s in ledger if s.id != entry_id]


def _threshold(s: Suspicion, limits: Limits) -> int:
    return limits.raise_at * (DISMISSED_FACTOR if s.dismissed else 1)


def _kept(ledger: Any) -> list[Suspicion]:
    return [s for s in ledger if s.score > 0]
