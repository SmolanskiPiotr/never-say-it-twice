"""Safe file writes: an exclusive lock, and replacing a file in one step.

Readers never see half a file: a write goes to a temp file in the same folder, is flushed to disk,
and then takes the target's place with os.replace (atomic on Linux and macOS). Writers never lose
each other's changes: they hold the lock while they read, edit and write.
"""

from __future__ import annotations

import contextlib
import errno
import fcntl
import os
import stat
import tempfile
import time
from pathlib import Path
from typing import Iterator

LOCK_POLL_S = 0.02  # how often a waiting writer tries the lock again
NEW_FILE_MODE = 0o644  # rw-r--r--, like a file a person creates
TEMP_SUFFIX = ".tmp"


class LockTimeout(Exception):
    """Another writer held the lock for longer than the settings allow."""


@contextlib.contextmanager
def locked(lock_path: Path, timeout_s: float) -> Iterator[None]:
    """Hold an exclusive lock on `lock_path` (created if missing) for the `with` block."""
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(lock_path, os.O_RDWR | os.O_CREAT, NEW_FILE_MODE)
    try:
        deadline = time.monotonic() + timeout_s
        while True:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError as exc:
                if exc.errno not in (errno.EWOULDBLOCK, errno.EAGAIN):
                    raise
                if time.monotonic() >= deadline:
                    raise LockTimeout(f"{lock_path} is held by another writer") from None
                time.sleep(LOCK_POLL_S)
        yield
    finally:
        os.close(fd)  # closing the descriptor releases the lock


def atomic_write(path: Path, text: str) -> None:
    """Replace `path` with `text` in one step, keeping the file's permissions."""
    mode = stat.S_IMODE(path.stat().st_mode) if path.exists() else NEW_FILE_MODE
    fd, temp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=TEMP_SUFFIX)
    replaced = False
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(temp, mode)
        os.replace(temp, path)
        replaced = True
    finally:
        if not replaced:
            with contextlib.suppress(FileNotFoundError):
                os.unlink(temp)


def remove_stale_temps(path: Path) -> None:
    """Delete temp files left by a crashed write to `path`. Call only while holding the lock."""
    for leftover in path.parent.glob(f".{path.name}.*{TEMP_SUFFIX}"):
        with contextlib.suppress(FileNotFoundError):
            leftover.unlink()


def read_text(path: Path) -> str:
    """The file's text exactly as stored (no newline translation); "" if it doesn't exist."""
    try:
        with path.open(encoding="utf-8", newline="") as f:
            return f.read()
    except FileNotFoundError:
        return ""


def read_head(path: Path, max_bytes: int) -> str:
    """The file's first max_bytes as text (bad bytes replaced); "" if it's missing or unreadable."""
    try:
        with path.open("rb") as f:
            return f.read(max_bytes).decode("utf-8", errors="replace")
    except OSError:
        return ""
