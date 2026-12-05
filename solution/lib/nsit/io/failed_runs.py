"""failed_runs.json in the local state folder: commands that failed, with the code fingerprint
they failed on (hooks/same_code.py). Local to this machine; never in the repo.

A damaged file is reported whole (core.suspicions.Unreadable, like the ledger) and never
rewritten by a change: the person decides what to do with it.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Callable, Dict

from nsit.core.suspicions import Unreadable
from nsit.io.files import atomic_write, locked, read_text
from nsit.io.session import LOCK_NAME

FILE = "failed_runs.json"
Runs = Dict[str, str]  # bare command -> code fingerprint; a runtime alias: 3.8 needs typing.Dict


def path(state_dir: Path) -> Path:
    return state_dir / FILE


def load(state_dir: Path) -> Runs:
    text = read_text(path(state_dir))
    if not text:
        return {}
    try:
        data = json.loads(text)
    except ValueError as exc:
        raise Unreadable(f"it is not valid JSON ({exc})", str(path(state_dir))) from exc
    if not isinstance(data, dict) or not all(
        isinstance(k, str) and isinstance(v, str) for k, v in data.items()
    ):
        raise Unreadable("it is not a table of commands and fingerprints", str(path(state_dir)))
    return data


def change(state_dir: Path, how: Callable[[Runs], Runs], lock_timeout_s: float) -> Runs:
    """Apply `how` under the lock; written only if something changed. Returns the new table."""
    with locked(state_dir / LOCK_NAME, lock_timeout_s):
        old = load(state_dir)
        new = how(dict(old))
        if new != old:
            atomic_write(path(state_dir), json.dumps(new, indent=1, sort_keys=True) + "\n")
        return new
