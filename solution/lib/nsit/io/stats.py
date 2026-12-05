"""stats.json in the local state folder: per entry (`kind:id`, see hooks/common.key), how often
it was shown and broken.

Used later to retire rules that never matter (shown never) and to offer a block for rules that
keep being broken. Local to this machine; never in the repo.
"""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from typing import Any, Iterable

from nsit.io.files import atomic_write, locked, read_text
from nsit.io.session import LOCK_NAME

STATS_FILE = "stats.json"
SHOWN = "times_shown"
BROKEN = "times_broken"
COUNTERS = {SHOWN: "last_shown_utc", BROKEN: "last_broken_utc"}  # counter -> its time stamp


def load(state_dir: Path) -> dict[str, dict[str, Any]]:
    text = read_text(state_dir / STATS_FILE)
    try:
        data = json.loads(text) if text else {}
    except ValueError:
        return {}  # damaged stats only lose counts; they never block work
    return data if isinstance(data, dict) else {}


def record(
    state_dir: Path, ids: Iterable[str], counter: str, now_utc: dt.datetime, lock_timeout_s: float
) -> None:
    """Add one to `counter` (SHOWN or BROKEN) for each id, and stamp when it last happened."""
    ids = list(ids)
    if not ids:
        return
    stamp = now_utc.strftime("%Y-%m-%dT%H:%M:%SZ")
    with locked(state_dir / LOCK_NAME, lock_timeout_s):
        data = load(state_dir)
        for entry_id in ids:
            item = data.get(entry_id)
            item = item if isinstance(item, dict) else {}
            count = item.get(counter)
            item[counter] = (count if isinstance(count, int) else 0) + 1
            item[COUNTERS[counter]] = stamp
            data[entry_id] = item
        atomic_write(state_dir / STATS_FILE, json.dumps(data, indent=1, sort_keys=True) + "\n")
