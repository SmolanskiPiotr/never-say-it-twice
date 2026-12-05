"""The rule files in `.memory/`: reading them, and changing one entry at a time.

Every change follows the same steps (docs/architecture.md, "Store"):
1. take the lock on `.memory/.lock`;
2. re-read the file *under the lock*, so another session's write is never lost;
3. edit one block of text (core/blocks.py), leaving every other byte as it was;
4. write the new text atomically;
5. read it back and check it. If the file doesn't split, or the entry doesn't read back exactly
   as intended, the original bytes are put back and the change is refused.

This module doesn't scan for secrets or check similarity and budgets: `mem` does that before
calling it. It assumes the Entry it is given has already passed validation.
"""

from __future__ import annotations

import dataclasses
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from nsit.core import blocks, history
from nsit.core.blocks import RuleFile
from nsit.core.model import Entry, Kind
from nsit.core.problems import Problem
from nsit.core.secrets import Scanner, hard
from nsit.core.settings import Settings
from nsit.core.tomlwrite import render_entry
from nsit.core.validate import check_kind, parse_entry
from nsit.io.files import atomic_write, locked, read_text, remove_stale_temps

MEMORY_DIR = ".memory"
LOCK_NAME = ".lock"


@dataclass(frozen=True)
class KindFile:
    kind: Kind
    path: Path
    entries: tuple[Entry, ...]  # the usable entries; ones with errors are left out
    problems: tuple[Problem, ...]
    readable: bool = True  # False: the file didn't parse or split, so none of it is used
    blocks_seen: int = 0  # for an unreadable file: its `[[entry]]` header lines


@dataclass(frozen=True)
class EditResult:
    ok: bool
    path: Path
    block: str  # the block as written ("" for a removal or a refusal)
    problems: tuple[Problem, ...] = ()
    entry: Entry | None = None  # the entry as written (None for a removal or a refusal)
    previous: Entry | None = None  # for a replacement, the entry it replaced


# An edit takes the file as it is now and returns its new text (or None and the reasons why
# not) and the entry it wrote (None for a removal).
Change = Callable[[RuleFile], "tuple[str | None, list[Problem], Entry | None]"]


class Store:
    def __init__(self, repo_root: Path, settings: Settings) -> None:
        self.dir = repo_root / MEMORY_DIR
        self.settings = settings

    def path(self, kind: Kind) -> Path:
        return self.dir / kind.file_name

    # --- reading: no lock needed, since every write replaces a file in one step ----------------

    def load(self, kind: Kind) -> KindFile:
        path = self.path(kind)
        text = read_text(path)
        rule_file, problems = blocks.split(text, kind.file_name)
        if rule_file is None:
            seen = blocks.header_count(text)
            return KindFile(kind, path, (), tuple(problems), readable=False, blocks_seen=seen)
        entries = []
        for block in rule_file.blocks:
            entry, entry_problems = parse_entry(kind, block.raw, self.settings)
            problems.extend(entry_problems)
            if entry is not None:
                entries.append(entry)
        problems.extend(check_kind(kind, entries, self.settings))
        return KindFile(kind, path, tuple(entries), tuple(problems))

    def load_all(self) -> list[KindFile]:
        return [self.load(kind) for kind in Kind]

    def holding_secrets(self, extra: tuple[str, ...]) -> dict[tuple[Kind, str], str]:
        """Every stored entry with a hard secret finding, as (kind, id) -> "file: id (what it
        looked like)". These are never shown to Claude: not by the hooks, `mem list` or
        `mem show`.

        Only the hard tier: soft words in stored rules were reviewed when written, or written by
        a person (docs/design-notes.md, "Secrets").
        """
        scanner = Scanner(extra)
        found: dict[tuple[Kind, str], str] = {}
        for kind in Kind:
            rule_file, _ = blocks.split(read_text(self.path(kind)), kind.file_name)
            for number, block in enumerate(rule_file.blocks if rule_file else (), start=1):
                findings = hard(scanner.scan(block.raw))
                if findings:
                    entry_id = str(block.raw.get("id", "?"))
                    # Name it by position if the id itself is what looks secret.
                    secret_id = hard(scanner.scan_text(entry_id, "id"))
                    shown = f"entry {number}" if secret_id else entry_id
                    found[(kind, entry_id)] = f"{kind.file_name}: {shown} ({findings[0].kind})"
        return found

    def block_text(self, kind: Kind, entry_id: str) -> str | None:
        """The entry's text exactly as stored in its file (comments and formatting included)."""
        rule_file, _ = blocks.split(read_text(self.path(kind)), kind.file_name)
        if rule_file is None:
            return None
        found = blocks.find(rule_file, entry_id)
        return rule_file.blocks[found[0]].text if len(found) == 1 else None

    def copies(self, kind: Kind, entry_id: str) -> int:
        """How many blocks hold this id (more than one only after a bad merge)."""
        rule_file, _ = blocks.split(read_text(self.path(kind)), kind.file_name)
        return len(blocks.find(rule_file, entry_id)) if rule_file else 0

    # --- changing one entry --------------------------------------------------------------------

    def add(self, entry: Entry) -> EditResult:
        def change(rule_file: RuleFile) -> tuple[str | None, list[Problem], Entry | None]:
            if blocks.find(rule_file, entry.id):
                return None, [_problem(entry, f"already exists in {entry.kind.file_name}")], None
            return blocks.appended(rule_file, render_entry(entry)), [], entry

        return self._edit(entry.kind, change, entry.id)

    def replace(
        self,
        entry: Entry,
        absorbed: tuple[Entry, ...] = (),
        widened: bool = False,
        old_id: str | None = None,
    ) -> EditResult:
        """Replace the entry with the same id, keeping its history (core/history.py): the old
        text joins `rejected` and `flips` goes up when the text changes. With `absorbed` (a
        merge), the old text isn't rejected and the absorbed rules' history carries over;
        removing them is the caller's step. `widened` (the new text still says all the old one
        did) is a merge of nothing: no rejected position, no flip, and the stored `source` kept.
        The stored entry is read under the lock, so a change made meanwhile by another session
        isn't lost. With `old_id` (a rename), the entry stored under that id is the one replaced,
        in place, and the new id must not be in the file yet."""

        replaced: list[Entry] = []
        stored_id = old_id or entry.id

        def change(rule_file: RuleFile) -> tuple[str | None, list[Problem], Entry | None]:
            found = blocks.find(rule_file, stored_id)
            if len(found) != 1:
                return None, [_not_one(stored_id, entry.kind, len(found))], None
            if old_id is not None and blocks.find(rule_file, entry.id):
                return None, [_not_one(entry.id, entry.kind, 2)], None
            old, _ = parse_entry(entry.kind, rule_file.blocks[found[0]].raw, self.settings)
            replaced.extend([old] if old is not None else [])
            if old is None:
                new = entry
            elif absorbed:
                new = history.merged(old, entry, absorbed)
            elif widened:
                new = history.widened(old, entry)
            else:
                new = history.superseded(old, entry)
            return blocks.replaced(rule_file, found[0], render_entry(new)), [], new

        result = self._edit(entry.kind, change, entry.id)
        return dataclasses.replace(result, previous=replaced[0]) if replaced else result

    def remove(self, kind: Kind, entry_id: str) -> EditResult:
        """Remove the entry; every copy, if a merge left the id in the file more than once."""

        def change(rule_file: RuleFile) -> tuple[str | None, list[Problem], Entry | None]:
            found = blocks.find(rule_file, entry_id)
            if not found:
                return None, [_not_one(entry_id, kind, 0)], None
            return blocks.removed(rule_file, found), [], None

        return self._edit(kind, change, entry_id)

    def _edit(self, kind: Kind, change: Change, entry_id: str) -> EditResult:
        path = self.path(kind)
        self.dir.mkdir(parents=True, exist_ok=True)
        with locked(self.dir / LOCK_NAME, self.settings.state.lock_timeout_s):
            remove_stale_temps(path)
            existed = path.exists()
            original = read_text(path)
            rule_file, problems = blocks.split(original, kind.file_name)
            if rule_file is None:
                return EditResult(False, path, "", tuple(problems))
            new_text, problems, written = change(rule_file)
            if new_text is None:
                return EditResult(False, path, "", tuple(problems))
            atomic_write(path, new_text)
            problems = self._read_back(kind, path, entry_id, written)
            if problems:
                _restore(path, original, existed)
                return EditResult(False, path, "", tuple(problems))
        return EditResult(True, path, render_entry(written) if written else "", entry=written)

    def _read_back(
        self, kind: Kind, path: Path, entry_id: str, expected: Entry | None
    ) -> list[Problem]:
        """Check the file as it is now on disk. An empty list means the write is good."""
        rule_file, problems = blocks.split(read_text(path), kind.file_name)
        if rule_file is None:
            return problems
        found = blocks.find(rule_file, entry_id)
        if expected is None:
            return [_not_one(entry_id, kind, len(found))] if found else []
        if len(found) != 1:
            return [_not_one(entry_id, kind, len(found))]
        entry, problems = parse_entry(kind, rule_file.blocks[found[0]].raw, self.settings)
        if entry != expected:
            return [*problems, _problem(expected, "did not read back as written")]
        return []


def _restore(path: Path, original: str, existed: bool) -> None:
    if existed:
        atomic_write(path, original)
    else:
        path.unlink()


def _problem(entry: Entry, message: str) -> Problem:
    return Problem(entry.id, "id", message)


def _not_one(entry_id: str, kind: Kind, count: int) -> Problem:
    if count == 0:
        return Problem(entry_id, "id", f"is not in {kind.file_name}")
    return Problem(entry_id, "id", f"appears {count} times in {kind.file_name}; see /mem doctor")
