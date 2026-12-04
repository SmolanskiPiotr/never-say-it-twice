"""A rule file as a preamble and one block of text per `[[entry]]`.

The store edits files one block at a time (add, replace, remove), so every byte outside the
changed block, including hand formatting and comments, stays exactly as it was. That makes the
diff a person reviews exactly the rule that changed. See docs/architecture.md, "Store".

Splitting rules:
- A block starts at an `[[entry]]` header line and runs up to the next one.
- Comment lines directly above a header (no blank line between) belong to that header's block,
  so removing an entry removes its comment too. Blank lines stay with the block above.
- The preamble is everything before the first block. It may hold only comments and blank lines.

The split is checked against a parse of the whole file: if the blocks don't parse to exactly the
same entries (say, a `[[entry]]` line inside a multi-line string), the file is reported, never
guessed at.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Mapping, Sequence

from nsit.core import tomlread
from nsit.core.problems import Problem

HEADER = re.compile(r"[ \t]*\[\[[ \t]*entry[ \t]*\]\][ \t]*(?:#.*)?(?:\r\n|\r|\n)?")
COMMENT = re.compile(r"[ \t]*#.*(?:\r\n|\r|\n)?")


@dataclass(frozen=True)
class Block:
    text: str  # the exact text, from its leading comments to just before the next block
    raw: Mapping[str, Any]  # the parsed entry table


@dataclass(frozen=True)
class RuleFile:
    preamble: str
    blocks: tuple[Block, ...]

    def join(self) -> str:
        return self.preamble + "".join(block.text for block in self.blocks)


def split(text: str, file_name: str) -> tuple[RuleFile | None, list[Problem]]:
    """Split a rule file into blocks. Returns None, with the reasons, when that isn't safe."""
    try:
        whole = tomlread.loads(text)
    except tomlread.TOMLDecodeError as exc:
        return None, [Problem(file_name, "", f"is not valid TOML: {exc}")]

    entries, problems = _entries(whole, file_name)
    if problems:
        return None, problems

    lines = text.splitlines(keepends=True)
    starts = _block_starts(lines)
    # Any key in the preamble would be a top-level key, which _entries() already refused.
    preamble = "".join(lines[: starts[0]]) if starts else text

    bounds = zip(starts, [*starts[1:], len(lines)])
    blocks = tuple(_block("".join(lines[a:b])) for a, b in bounds)
    if len(blocks) != len(entries) or any(b.raw != e for b, e in zip(blocks, entries)):
        return None, [
            Problem(
                file_name,
                "",
                "can't be split into one block per [[entry]] safely "
                "(is there an [[entry]] line inside a multi-line string?)",
            )
        ]
    return RuleFile(preamble, blocks), []


def _entries(whole: Mapping[str, Any], file_name: str) -> tuple[list[Any], list[Problem]]:
    extra = sorted(whole.keys() - {"entry"})
    if extra:
        found = ", ".join(extra)
        return [], [Problem(file_name, "", f"may hold only [[entry]] blocks; found: {found}")]
    entries = whole.get("entry", [])
    if not isinstance(entries, list):
        return [], [Problem(file_name, "entry", "must be written as [[entry]] blocks")]
    return entries, []


def _block_starts(lines: list[str]) -> list[int]:
    """Line index where each block starts: its header, or the comments right above it."""
    starts: list[int] = []
    for i, line in enumerate(lines):
        if HEADER.fullmatch(line):
            start = i
            floor = starts[-1] + 1 if starts else 0
            while start > floor and COMMENT.fullmatch(lines[start - 1]):
                start -= 1
            starts.append(start)
    return starts


def _block(text: str) -> Block:
    parsed = _loads(text) or {}
    entries = parsed.get("entry")
    if set(parsed) == {"entry"} and isinstance(entries, list) and len(entries) == 1:
        return Block(text, entries[0])
    # Doesn't stand alone as exactly one entry; split() notices the mismatch and refuses.
    return Block(text, {})


def _loads(text: str) -> dict[str, Any] | None:
    """Parse a piece of a file that parsed as a whole. None if the piece alone doesn't parse."""
    try:
        return tomlread.loads(text)
    except tomlread.TOMLDecodeError:
        return None


# --- edits: each returns the whole new file text, touching only one block ---------------------


def find(rule_file: RuleFile, entry_id: str) -> list[int]:
    """Indexes of the blocks with this id: none, one, or (after a bad merge) several."""
    return [i for i, block in enumerate(rule_file.blocks) if block.raw.get("id") == entry_id]


def appended(rule_file: RuleFile, new_block: str) -> str:
    """Add a block at the end, after one blank line."""
    text = rule_file.join()
    if text and not text.endswith("\n"):
        text += "\n"
    if text.strip() and not text.endswith("\n\n"):
        text += "\n"
    return text + new_block


def replaced(rule_file: RuleFile, index: int, new_block: str) -> str:
    """Swap one block's entry for a new one, keeping its comments and the blank lines after it."""
    lead, _, tail = _parts(rule_file.blocks[index].text)
    return _with(rule_file, index, lead + new_block + tail)


def removed(rule_file: RuleFile, indexes: Sequence[int]) -> str:
    """Drop these blocks, each with its comments and the blank lines after it."""
    dropped = set(indexes)
    texts = [b.text for i, b in enumerate(rule_file.blocks) if i not in dropped]
    return rule_file.preamble + "".join(texts)


def entry_lines(rule_file: RuleFile, index: int) -> tuple[int, int]:
    """The 1-based first and last line of one block's entry (no comments or blank lines)."""
    before = rule_file.preamble + "".join(b.text for b in rule_file.blocks[:index])
    lead, entry, _ = _parts(rule_file.blocks[index].text)
    first = len(before.splitlines()) + len(lead.splitlines()) + 1
    return first, first + len(entry.splitlines()) - 1


def header_count(text: str) -> int:
    """How many `[[entry]]` header lines the text has (for a file that can't be parsed)."""
    return sum(1 for line in text.splitlines(keepends=True) if HEADER.fullmatch(line))


def _with(rule_file: RuleFile, index: int, text: str) -> str:
    texts = [block.text for block in rule_file.blocks]
    texts[index] = text
    return rule_file.preamble + "".join(texts)


def _parts(text: str) -> tuple[str, str, str]:
    """A block's leading comments, its entry, and the comments or blank lines after it."""
    lines = text.splitlines(keepends=True)
    start = 0
    while start < len(lines) and not HEADER.fullmatch(lines[start]):
        start += 1
    end = len(lines)
    while end > start + 1 and (not lines[end - 1].strip() or COMMENT.fullmatch(lines[end - 1])):
        end -= 1
    return "".join(lines[:start]), "".join(lines[start:end]), "".join(lines[end:])
