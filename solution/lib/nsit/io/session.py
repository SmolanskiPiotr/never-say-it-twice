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
from typing import Any, Iterable

from nsit.io.files import atomic_write, locked, read_text

LOCK_NAME = ".lock"
SHOWN = "shown"  # session key: entry ids already put in front of Claude this session
CAPTURE = "capture"  # session key: this turn's prompt may state a rule; the Stop sweep asks
ERROR_LOG = "errors.log"
ERRORS_SEEN = "errors.seen"  # how many error-log lines SessionStart has already reported
SECONDS_PER_DAY = 86400
UNSAFE_ID_CHARS = re.compile(r"[^A-Za-z0-9_-]")


def session_path(state_dir: Path, session_id: str) -> Path:
    safe = UNSAFE_ID_CHARS.sub("_", session_id) or "unknown"
    return state_dir / f"session-{safe}.json"


def load(state_dir: Path, session_id: str) -> dict[str, Any]:
    text = read_text(session_path(state_dir, session_id))
    try:
        data = json.loads(text) if text else {}
    except ValueError:
        return {}  # a damaged session file only means things may be shown twice
    return data if isinstance(data, dict) else {}


def update(state_dir: Path, session_id: str, key: str, item: str, lock_timeout_s: float) -> bool:
    """Add `item` to the list at `key`. False if it was already there (so: already done)."""
    with locked(state_dir / LOCK_NAME, lock_timeout_s):
        data = load(state_dir, session_id)
        items = data.get(key)
        items = items if isinstance(items, list) else []
        if item in items:
            return False
        data[key] = [*items, item]
        atomic_write(session_path(state_dir, session_id), json.dumps(data, indent=1) + "\n")
        return True


def log_error(state_dir: Path, line: str, lock_timeout_s: float) -> None:
    with locked(state_dir / LOCK_NAME, lock_timeout_s):
        path = state_dir / ERROR_LOG
        atomic_write(path, read_text(path) + line.rstrip("\n") + "\n")


def add_all(
    state_dir: Path, session_id: str, key: str, items: Iterable[str], lock_timeout_s: float
) -> None:
    """Add every item to the list at `key` (once each)."""
    with locked(state_dir / LOCK_NAME, lock_timeout_s):
        data = load(state_dir, session_id)
        current = data.get(key)
        current = current if isinstance(current, list) else []
        data[key] = current + [i for i in items if i not in current]
        atomic_write(session_path(state_dir, session_id), json.dumps(data, indent=1) + "\n")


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


def put(state_dir: Path, session_id: str, key: str, value: Any, lock_timeout_s: float) -> None:
    with locked(state_dir / LOCK_NAME, lock_timeout_s):
        data = load(state_dir, session_id)
        data[key] = value
        atomic_write(session_path(state_dir, session_id), json.dumps(data, indent=1) + "\n")


def take(state_dir: Path, session_id: str, key: str, lock_timeout_s: float) -> Any:
    """Remove `key` and return what it held (None if it wasn't there), in one locked step."""
    with locked(state_dir / LOCK_NAME, lock_timeout_s):
        data = load(state_dir, session_id)
        if key not in data:
            return None
        value = data.pop(key)
        atomic_write(session_path(state_dir, session_id), json.dumps(data, indent=1) + "\n")
        return value
