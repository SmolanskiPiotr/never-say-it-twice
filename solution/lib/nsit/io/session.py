"""Per-session state and the error log, both in the local state folder (never in the repo).

`session-<id>.json` remembers what this session has already been shown or told, so a hook says
each thing once. `errors.log` keeps one line per hook failure, so `/mem doctor` and the next
SessionStart can report failures that couldn't be shown when they happened.
"""

from __future__ import annotations

import contextlib
import json
import re
from pathlib import Path
from typing import Any, Callable, Iterable, Iterator

from nsit.io.files import atomic_write, locked, read_text

LOCK_NAME = ".lock"
SHOWN = "shown"  # session key: entry ids already put in front of Claude this session
CAPTURE = "capture"  # session key: this turn's prompt may state a rule; the Stop sweep asks
INDEXED = "indexed"  # session key: ids of command rules in the session-start index
CHECKS_TOLD = "checks_told"  # session key: "script:state" the person was told needs approving
BROKEN = "broken"  # session key: ids of rules broken this session (counted once each)
EXPIRED = "expired"  # session key: "kind:id" of entries SessionStart found expired
FAILURES = "failures"  # session key: failed commands and what ran after them (core/failures.py)
SUSPICION_RAISED = "suspicion_raised"  # session key: the suspicion raised (at most one)
WRITTEN = "written_commands"  # session key: hashes of commands the person wrote this turn
TOOL_CALLS = "tool_calls"  # session key: Bash/Edit/Write calls this turn, for the gotcha sweep
ERROR_LOG = "errors.log"
ERRORS_SEEN = "errors.seen"  # how many error-log lines SessionStart has already reported
REPORTED = "reported_errors"  # session key: kinds of hook failure the person was already told of
SECONDS_PER_DAY = 86400
UNSAFE_ID_CHARS = re.compile(r"[^A-Za-z0-9_-]")


def session_path(state_dir: Path, session_id: str) -> Path:
    safe = UNSAFE_ID_CHARS.sub("_", session_id) or "unknown"
    return state_dir / f"session-{safe}.json"


class Session:
    """One Claude Code session's file. Every change is one locked read-change-write."""

    def __init__(self, state_dir: Path, session_id: str, lock_timeout_s: float) -> None:
        self.state_dir = state_dir
        self.path = session_path(state_dir, session_id)
        self.lock_timeout_s = lock_timeout_s

    def load(self) -> dict[str, Any]:
        text = read_text(self.path)
        try:
            data = json.loads(text) if text else {}
        except ValueError:
            return {}  # a damaged session file only means things may be shown twice
        return data if isinstance(data, dict) else {}

    def add(self, key: str, items: Iterable[str]) -> list[str]:
        """Add the items to the list at `key`; returns the ones that weren't there yet."""
        with self._edit() as data:
            current = data.get(key)
            current = current if isinstance(current, list) else []
            new = [i for i in dict.fromkeys(items) if i not in current]
            data[key] = current + new
        return new

    def put(self, key: str, value: Any) -> None:
        with self._edit() as data:
            data[key] = value

    def change(self, key: str, how: Callable[[Any], Any]) -> Any:
        """Replace the value at `key` (None if missing) with `how(value)`; returns the new one."""
        with self._edit() as data:
            data[key] = how(data.get(key))
            return data[key]

    def take(self, key: str) -> Any:
        """Remove `key` and return what it held (None if it wasn't there), in one locked step."""
        with self._edit() as data:
            return data.pop(key, None)

    @contextlib.contextmanager
    def _edit(self) -> Iterator[dict[str, Any]]:
        with locked(self.state_dir / LOCK_NAME, self.lock_timeout_s):
            data = self.load()
            yield data
            # Always written, even unchanged: the file's age is what remove_old goes by.
            atomic_write(self.path, json.dumps(data, indent=1) + "\n")


def log_error(state_dir: Path, line: str, lock_timeout_s: float) -> None:
    with locked(state_dir / LOCK_NAME, lock_timeout_s):
        path = state_dir / ERROR_LOG
        atomic_write(path, read_text(path) + line.rstrip("\n") + "\n")


def new_error_lines(state_dir: Path, lock_timeout_s: float) -> list[str]:
    """Error-log lines added since the last call, which are then counted as reported."""
    with locked(state_dir / LOCK_NAME, lock_timeout_s):
        lines = read_text(state_dir / ERROR_LOG).splitlines()
        marker = state_dir / ERRORS_SEEN
        seen_text = read_text(marker).strip()
        seen = int(seen_text) if seen_text.isdigit() else 0
        if seen > len(lines):  # the log was cleared or replaced
            seen = 0
        atomic_write(marker, f"{len(lines)}\n")
        return lines[seen:]


def remove_old(state_dir: Path, max_age_days: int, now: float) -> int:
    """Delete session files not touched for `max_age_days`. Returns how many went."""
    removed = 0
    for path in state_dir.glob("session-*.json"):
        with contextlib.suppress(FileNotFoundError):
            if now - path.stat().st_mtime > max_age_days * SECONDS_PER_DAY:
                path.unlink()
                removed += 1
    return removed
