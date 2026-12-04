"""Duplicate detection on every add (docs/design-notes.md, "Keeping it lean").

Two entries are *similar* when they share an id, or when they apply in the same place (same scope
or trigger) and their texts share enough meaningful words. A similar entry means the new one
should probably replace it instead of sitting next to it, possibly contradicting it.
"""

from __future__ import annotations

import re
from typing import Iterable

from nsit.core.model import Entry
from nsit.core.settings import Settings

WORD = re.compile(r"[a-z0-9]+")
MIN_WORD_CHARS = 3
STOP_WORDS = frozenset(
    [
        "the",
        "and",
        "for",
        "with",
        "that",
        "this",
        "from",
        "into",
        "when",
        "then",
        "than",
        "not",
        "are",
        "was",
        "were",
        "has",
        "have",
        "had",
        "but",
        "you",
        "your",
        "our",
        "its",
        "use",
        "used",
        "using",
        "any",
        "all",
        "can",
        "will",
        "should",
        "must",
        "don't",
        "dont",
        "never",
        "always",
        "only",
        "also",
        "just",
        "here",
        "there",
        "what",
        "which",
        "who",
        "how",
    ]
)


def words(text: str) -> set[str]:
    return {
        w for w in WORD.findall(text.lower()) if len(w) >= MIN_WORD_CHARS and w not in STOP_WORDS
    }


def same_place(a: Entry, b: Entry) -> bool:
    """Do the two entries apply in the same place?"""
    if a.scope.is_empty and b.scope.is_empty and a.trigger is None and b.trigger is None:
        return True
    if set(a.scope.paths) & set(b.scope.paths):
        return True
    if a.scope.content is not None and a.scope.content == b.scope.content:
        return True
    if a.scope.task and b.scope.task and a.scope.task.lower() == b.scope.task.lower():
        return True
    return a.trigger is not None and a.trigger == b.trigger


def overlap_percent(a: str, b: str) -> tuple[int, int]:
    """Shared meaningful words, and what share of the shorter text they make up (0-100)."""
    wa, wb = words(a), words(b)
    if not wa or not wb:
        return 0, 0
    shared = len(wa & wb)
    return shared, shared * 100 // min(len(wa), len(wb))


def similar(new: Entry, existing: Iterable[Entry], settings: Settings) -> list[Entry]:
    """The existing entries that `new` looks like. The caller leaves `new` itself out."""
    limits = settings.similar
    found = []
    for old in existing:
        if old.id == new.id:
            found.append(old)
            continue
        shared, percent = overlap_percent(new.text, old.text)
        if (
            same_place(new, old)
            and shared >= limits.min_shared_words
            and percent >= limits.min_overlap_percent
        ):
            found.append(old)
    return found
