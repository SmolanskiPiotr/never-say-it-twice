"""Gathering the facts that decide expiry and staleness (core/expiry.py), once per session start.

Only what the entries need is gathered: one `git grep` for every anchor, a few git calls per
branch, a capped read per file_contains, one `git ls-files` for path globs, and a capped scan of
tracked files for content regexes (only if an entry has one). Anything that can't be answered is
left out of the facts, which makes the verdict "unknown", never "expired" or "stale".
"""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path

from nsit.core import expiry, match
from nsit.core.settings import Settings
from nsit.io import git
from nsit.io.store import MEMORY_DIR


def gather(root: Path, needs: expiry.Needs, now_utc: datetime, settings: Settings) -> expiry.Facts:
    timeout = settings.git.timeout_s
    files = git.tracked_files(root, timeout) if needs.globs or needs.contents else None
    files = [f for f in files if not f.startswith(f"{MEMORY_DIR}/")] if files is not None else None
    return expiry.Facts(
        now_utc=now_utc,
        merged=_merged(root, needs.branches, settings),
        present=git.tracked_texts_found(root, needs.anchors, MEMORY_DIR, timeout),
        globs_matched=_globs_matched(needs.globs, files),
        contents_matched=_contents_matched(root, needs.contents, files, settings),
        contains={
            (path, text): held
            for path, text in needs.files
            if (held := _file_holds(root, path, text, settings.matching.max_scan_bytes)) is not None
        },
    )


def _merged(root: Path, branches: frozenset[str], settings: Settings) -> dict[str, bool]:
    """Merged means: the branch's tip is in the main line's history, but reached through a merge,
    not on the main line's own first-parent line. A branch just created from main, with no
    commits of its own, is on that line, so it isn't counted as merged. The price: fast-forward
    and squash merges aren't detected, and such a rule stays active (never ends early)."""
    timeout, limit = settings.git.timeout_s, settings.git.history_scanned
    main = git.main_line(root, timeout) if branches else None
    if main is None:
        return {}
    own_line: set[str] | None = None
    subjects: list[str] | None = None
    merged: dict[str, bool] = {}
    for branch in branches:
        ref = git.branch_ref(root, branch, timeout)
        if ref is not None:
            if own_line is None:
                own_line = git.first_parent_line(root, main, limit, timeout)
            answer = _tip_merged(root, ref, main, own_line, timeout)
            if answer is not None:
                merged[branch] = answer
            continue
        # Not here (deleted after merging, or never fetched): look for a merge commit naming it.
        if subjects is None:
            subjects = git.merge_subjects(root, main, limit, timeout)
        if subjects is not None and expiry.named_in_merge(branch, subjects):
            merged[branch] = True
    return merged


def _tip_merged(
    root: Path, ref: str, main: str, own_line: set[str] | None, timeout: float
) -> bool | None:
    in_history = git.is_ancestor(root, ref, main, timeout)
    if not in_history:
        return in_history  # False, or None if git couldn't tell
    tip = git.commit_id(root, ref, timeout)
    if tip is None or own_line is None:
        return None
    return tip not in own_line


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


def _globs_matched(globs: frozenset[str], files: list[str] | None) -> dict[str, bool]:
    if files is None:
        return {}
    return {g: any(match.glob_matches(g, f) for f in files) for g in globs}


def _contents_matched(
    root: Path, patterns: frozenset[str], files: list[str] | None, settings: Settings
) -> dict[str, bool]:
    """Which regexes match some tracked file's text. Unmatched ones are only known to be
    unmatched if every file was read; past `stale.max_files_scanned` they stay unknown."""
    if not patterns or files is None:
        return {}
    compiled = {p: re.compile(p, re.MULTILINE) for p in patterns}
    matched = dict.fromkeys(patterns, False)
    limit = settings.stale.max_files_scanned
    for f in files[:limit]:
        try:
            with (root / f).open("rb") as handle:
                text = handle.read(settings.matching.max_scan_bytes).decode("utf-8", "replace")
        except OSError:
            continue
        for p in [p for p, hit in matched.items() if not hit]:
            matched[p] = compiled[p].search(text) is not None
        if all(matched.values()):
            return matched
    if len(files) > limit:
        return {p: True for p, hit in matched.items() if hit}
    return matched
