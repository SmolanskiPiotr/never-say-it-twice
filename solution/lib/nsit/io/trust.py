"""The local trust list for check scripts (docs/design-notes.md, "Guardrail: check scripts").

`trust.json` in the local state folder maps each approved check script (repo-relative path) to
the sha256 of the content that was approved. A hook runs a check only if the script's current
content has that hash. A new or changed script is never run until the person approves it on
this machine, so a clone or a teammate's commit can't make hooks run code nobody looked at.
The list lives outside the repo, where no clone can reach it (like `direnv allow`).
"""

from __future__ import annotations

import hashlib
import json
from enum import Enum
from pathlib import Path

from nsit.io.files import atomic_write, locked, read_text
from nsit.io.session import LOCK_NAME

TRUST_FILE = "trust.json"


class State(str, Enum):
    TRUSTED = "trusted"
    NEW = "new"  # never approved here
    CHANGED = "changed"  # approved, but its content changed since
    MISSING = "missing"  # the script isn't there


def digest(script: Path) -> str | None:
    try:
        return hashlib.sha256(script.read_bytes()).hexdigest()
    except OSError:
        return None


def load(state_dir: Path) -> dict[str, str]:
    text = read_text(state_dir / TRUST_FILE)
    try:
        data = json.loads(text) if text else {}
    except ValueError:
        return {}  # a damaged list trusts nothing: checks are skipped, loudly
    return {str(k): str(v) for k, v in data.items()} if isinstance(data, dict) else {}


def state_of(root: Path, state_dir: Path, check: str) -> State:
    current = digest(root / check)
    if current is None:
        return State.MISSING
    approved = load(state_dir).get(check)
    if approved is None:
        return State.NEW
    return State.TRUSTED if approved == current else State.CHANGED


def approve(state_dir: Path, check: str, sha256: str, lock_timeout_s: float) -> None:
    with locked(state_dir / LOCK_NAME, lock_timeout_s):
        data = load(state_dir)
        data[check] = sha256
        atomic_write(state_dir / TRUST_FILE, json.dumps(data, indent=1, sort_keys=True) + "\n")
