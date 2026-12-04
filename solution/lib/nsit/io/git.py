"""The only place that runs git. Each call has a timeout; a failure gives None, not an exception.

Missing git, a folder that isn't a repo, a slow disk: all of these mean "git facts unavailable",
and the caller carries on without them (docs/architecture.md, failure table).
"""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Sequence


def run(args: Sequence[str], cwd: Path, timeout_s: float) -> str | None:
    """`git <args>` in `cwd`: its stdout without the trailing newline, or None if it failed."""
    try:
        result = subprocess.run(
            ["git", *args],
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=timeout_s,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode != 0:
        return None
    return result.stdout.rstrip("\n")


def user_name(cwd: Path, timeout_s: float) -> str | None:
    """`git config user.name`, used for said_by and recorded_by. Never the email address."""
    name = run(["config", "user.name"], cwd, timeout_s)
    return name.strip() if name and name.strip() else None


def toplevel(cwd: Path, timeout_s: float) -> Path | None:
    """The root of the working tree that holds `cwd`."""
    out = run(["rev-parse", "--show-toplevel"], cwd, timeout_s)
    return Path(out) if out else None


def common_dir(cwd: Path, timeout_s: float) -> Path | None:
    """The repo's shared .git folder: the same for every worktree of one repo."""
    out = run(["rev-parse", "--git-common-dir"], cwd, timeout_s)
    if not out:
        return None
    path = Path(out)
    return (path if path.is_absolute() else cwd / path).resolve()
