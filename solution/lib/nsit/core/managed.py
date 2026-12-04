"""Managed blocks: the only text the plugin writes into files people own (CLAUDE.md and others).

A managed block sits between a start and an end marker line. Writing it again replaces only what
is between the markers; text outside them is never touched. Without markers, the block is added at
the end of the file after one blank line. Markers that are broken (one missing, out of order, or
repeated) are reported, and the file is left alone: guessing could delete a person's text.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Markers:
    start: str
    end: str


MARKDOWN = Markers("<!-- never-say-it-twice:start -->", "<!-- never-say-it-twice:end -->")
HASH_COMMENT = Markers("# never-say-it-twice:start", "# never-say-it-twice:end")


def upsert(text: str, markers: Markers, body: str) -> tuple[str | None, str]:
    """The file text with the block set to `body`, or None and why the file can't be edited."""
    block = f"{markers.start}\n{body.rstrip(chr(10))}\n{markers.end}\n"
    lines = text.splitlines(keepends=True)
    starts = [i for i, line in enumerate(lines) if line.strip() == markers.start]
    ends = [i for i, line in enumerate(lines) if line.strip() == markers.end]
    if not starts and not ends:
        return _appended(text, block), ""
    if len(starts) != 1 or len(ends) != 1 or ends[0] < starts[0]:
        return None, (
            f"its {markers.start} / {markers.end} markers are broken (missing, repeated or out "
            "of order); fix them by hand, then run mem init again"
        )
    before = "".join(lines[: starts[0]])
    after = "".join(lines[ends[0] + 1 :])
    return before + block + after, ""


def removed(text: str, markers: Markers) -> tuple[str | None, str]:
    """The file text without the block (and the blank line before it), or None and why not.
    Unchanged if there is no block."""
    lines = text.splitlines(keepends=True)
    starts = [i for i, line in enumerate(lines) if line.strip() == markers.start]
    ends = [i for i, line in enumerate(lines) if line.strip() == markers.end]
    if not starts and not ends:
        return text, ""
    if len(starts) != 1 or len(ends) != 1 or ends[0] < starts[0]:
        return None, (
            f"its {markers.start} / {markers.end} markers are broken (missing, repeated or out "
            "of order); fix them by hand, then run mem init again"
        )
    first = starts[0] - 1 if starts[0] > 0 and not lines[starts[0] - 1].strip() else starts[0]
    return "".join(lines[:first] + lines[ends[0] + 1 :]), ""


def _appended(text: str, block: str) -> str:
    if not text.strip():
        return block
    if not text.endswith("\n"):
        text += "\n"
    if not text.endswith("\n\n"):
        text += "\n"
    return text + block
