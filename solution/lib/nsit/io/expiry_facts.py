"""Gathering the facts that decide expiry (core/expiry.py), once per session start.

Only what the entries need is gathered: one `git grep` for every anchor, a few git calls per
branch, and a capped read per file_contains. Anything git can't answer is left out of the facts,
which makes the verdict "unknown", never "expired".
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from nsit.core import expiry
from nsit.core.settings import Settings
from nsit.io import git
from nsit.io.store import MEMORY_DIR


def gather(root: Path, needs: expiry.Needs, now_utc: datetime, settings: Settings) -> expiry.Facts:
    timeout = settings.git.timeout_s
    return expiry.Facts(
        now_utc=now_utc,
        merged=_merged(root, needs.branches, settings),
        present=git.tracked_texts_found(root, needs.anchors, MEMORY_DIR, timeout),
        contains={
            (path, text): held
            for path, text in needs.files
            if (held := _file_holds(root, path, text, settings.matching.max_scan_bytes)) is not None
        },
    )


def _merged(root: Path, branches: frozenset[str], settings: Settings) -> dict[str, bool]:
    timeout = settings.git.timeout_s
    main = git.main_line(root, timeout) if branches else None
    if main is None:
        return {}
    subjects: list[str] | None = None
    merged: dict[str, bool] = {}
    for branch in branches:
        ref = git.branch_ref(root, branch, timeout)
        if ref is not None:
            answer = git.is_ancestor(root, ref, main, timeout)
            if answer is not None:
                merged[branch] = answer
            continue
        # Not here (deleted after merging, or never fetched): look for a merge commit naming it.
        if subjects is None:
            subjects = git.merge_subjects(root, main, settings.git.merge_commits_scanned, timeout)
        if subjects is not None and expiry.named_in_merge(branch, subjects):
            merged[branch] = True
    return merged


def _file_holds(root: Path, path: str, text: str, max_bytes: int) -> bool | None:
    """Whether the repo file at `path` holds `text`. False if it's missing; None if outside."""
    target = (root / path).resolve()
    if root.resolve() not in target.parents:
        return None  # never read outside the repo
    try:
        with target.open("rb") as f:
            return text in f.read(max_bytes).decode("utf-8", errors="replace")
    except OSError:
        return False
