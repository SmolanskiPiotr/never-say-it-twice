"""Per-session state and the error log, both in the local state folder (never in the repo).

`session-<id>.json` remembers what this session has already been shown or told, so a hook says
each thing once. `errors.log` keeps one line per hook failure, so `/mem doctor` and the next
SessionStart can report failures that couldn't be shown when they happened.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from nsit.io.files import atomic_write, locked, read_text

LOCK_NAME = ".lock"
ERROR_LOG = "errors.log"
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
