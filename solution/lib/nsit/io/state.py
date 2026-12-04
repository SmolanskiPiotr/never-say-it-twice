"""Where local state lives: outside the repo, so no clone can bring a pre-filled trust list.

`${XDG_STATE_HOME:-~/.local/state}/never-say-it-twice/<repo-id>/` (docs/design-notes.md, part 5).
The repo id comes from the repo's shared .git folder, so all worktrees of one repo share it.
"""

from __future__ import annotations

import hashlib
import os
from pathlib import Path
from typing import Mapping

PLUGIN = "never-say-it-twice"
REPO_ID_CHARS = 16  # of the sha256 hex digest: enough to never collide on one machine
STATE_DIR_MODE = 0o700  # only you can read your trust list and stats


def state_home(env: Mapping[str, str]) -> Path:
    """XDG_STATE_HOME if it is set to an absolute path (the XDG rule), else ~/.local/state."""
    configured = env.get("XDG_STATE_HOME", "")
    if configured and os.path.isabs(configured):
        return Path(configured)
    return Path(env.get("HOME") or Path.home()) / ".local" / "state"


def repo_id(common_dir: Path) -> str:
    digest = hashlib.sha256(str(common_dir.resolve()).encode("utf-8")).hexdigest()
    return digest[:REPO_ID_CHARS]


def repo_state_dir(common_dir: Path, env: Mapping[str, str]) -> Path:
    """This repo's state folder, created (private to you) if it doesn't exist yet."""
    path = state_home(env) / PLUGIN / repo_id(common_dir)
    path.mkdir(mode=STATE_DIR_MODE, parents=True, exist_ok=True)
    return path
