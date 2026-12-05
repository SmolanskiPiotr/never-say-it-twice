"""suspicions.json in the local state folder: the ledger of core/suspicions.py.

Local to this machine; never in the repo. Read and changed under the state lock. A damaged file
is reported whole (core.suspicions.Unreadable) and never rewritten by a change: the person
decides what to do with it.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Callable, List

from nsit.core import suspicions
from nsit.core.suspicions import Suspicion
from nsit.io.files import atomic_write, locked, read_text
from nsit.io.session import LOCK_NAME

LEDGER_FILE = "suspicions.json"
Change = Callable[[List[Suspicion]], List[Suspicion]]  # a runtime alias: 3.8 needs typing.List


def path(state_dir: Path) -> Path:
    return state_dir / LEDGER_FILE


def load(state_dir: Path) -> list[Suspicion]:
    """The ledger; [] if there is none yet. Raises suspicions.Unreadable if it is damaged."""
    where = path(state_dir)
    text = read_text(where)
    if not text:
        return []
    try:
        return suspicions.from_json(json.loads(text))
    except suspicions.Unreadable as exc:
        raise suspicions.Unreadable(str(exc), str(where)) from exc
    except ValueError as exc:
        raise suspicions.Unreadable(f"it is not valid JSON ({exc})", str(where)) from exc


def change(state_dir: Path, how: Change, lock_timeout_s: float) -> list[Suspicion]:
    """Apply `how` under the lock; written only if something changed. Returns the new ledger."""
    with locked(state_dir / LOCK_NAME, lock_timeout_s):
        old = load(state_dir)
        new = how(old)
        if new != old:
            body = json.dumps([s.to_json() for s in new], indent=1, sort_keys=True) + "\n"
            atomic_write(path(state_dir), body)
        return new
