"""Failed commands, and what ran after them (docs/design-notes.md, "Learning from failures").

The hooks only record facts; Claude judges them at Stop (agreed 2026-12-04):
- a failed Bash command, its exit code and the filtered end of its output;
- the commands that succeeded after it in the same turn (the same `prompt_id`).
Which of those, if any, fixed the failure is a question of meaning, so it's left to Claude.

Everything recorded passes the secret scanner first. No Claude reviews these writes, so any
finding, hard or soft, drops the text: a whole command, or a single output line.
Pure: data in, data out.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Sequence

from nsit.core.secrets import Scanner
from nsit.core.settings import Failures

EXIT_LINE = re.compile(r"^Exit code (\d+)$")
# A line a command printed with its own exit code, as Claude often adds: `EXIT: 1`,
# `BUILD EXIT=2`, `exit code: 127`, `TEST_EXIT=1`. A command that ends in `; echo $?` or pipes
# into `tail` exits 0 whatever happened, so this line is the only sign it failed
# (docs/rnd/masked-exit-codes.md).
PRINTED_CODE = re.compile(
    r"(?im)^\W*[a-z_ ]*(?:exit(?:[ _]?code|[ _]?status)?|rc|status)\W{0,3}[:=]?\s*(\d+)\s*$"
)


# What Claude wraps around a command to see less of its output or to print its exit code. Two
# runs of the same command with different wrappers are the same command (core.failures.bare).
WRAPPERS = (
    re.compile(r"\s*;\s*echo\b[^;|&]*\$(?:\?|\{?PIPESTATUS)[^;|&]*"),  # ; echo "EXIT: $?"
    re.compile(r"\s*(?<![|])\|\s*(?:tail|head)\b[^;|&]*"),  # | tail -n 40
    re.compile(r"\s*2>&1"),
)


def bare(command: str) -> str:
    """The command without the wrappers that only change what is shown of it."""
    for wrapper in WRAPPERS:
        command = wrapper.sub("", command)
    return " ".join(command.split())


PRINTS_CODE = re.compile(r"\$\?|PIPESTATUS")  # the command echoes an exit code itself


def printed_exit_code(output: str, command: str) -> int | None:
    """The first non-zero exit code `command` printed itself, or None. Only read when the
    command echoes `$?` or `${PIPESTATUS[…]}`, so `Status: 404` from a tool is never a code."""
    if not PRINTS_CODE.search(command):
        return None
    for found in PRINTED_CODE.findall(output):
        if int(found) != 0:
            return int(found)
    return None


def parse_error(error: str) -> tuple[int | None, list[str]]:
    """Claude Code's `error` text: the first line is `Exit code N`, then the command's stderr."""
    lines = error.splitlines()
    match = EXIT_LINE.match(lines[0]) if lines else None
    if match is None:
        return None, lines
    return int(match.group(1)), lines[1:]


@dataclass(frozen=True)
class Recorder:
    """Makes and updates failure records, with this repo's secret patterns and limits."""

    scanner: Scanner
    limits: Failures

    def clean_output(self, lines: Sequence[str]) -> tuple[list[str], int]:
        """The last lines of output, each cut to size, without any line that may hold a secret.

        Returns the lines kept and how many were withheld.
        """
        kept: list[str] = []
        withheld = 0
        for line in [ln for ln in lines if ln.strip()][-self.limits.output_lines :]:
            if self.scanner.scan_text(line, "output"):
                withheld += 1
            else:
                kept.append(_cut(line, self.limits.line_max_chars))
        return kept, withheld

    def record(
        self, command: str, error: str, prompt_id: str | None, now_utc: datetime
    ) -> dict[str, Any] | None:
        """A failure record, or None when the command itself may hold a secret."""
        if self.scanner.scan_text(command, "command"):
            return None
        exit_code, lines = parse_error(error)
        return self._record(command, exit_code, lines, prompt_id, now_utc)

    def printed(
        self, command: str, output: str, prompt_id: str | None, now_utc: datetime
    ) -> dict[str, Any] | None:
        """A failure record for a command the shell called a success but that printed a
        non-zero exit code itself; None if it printed none (or may hold a secret)."""
        code = printed_exit_code(output, command)
        if code is None or self.scanner.scan_text(command, "command"):
            return None
        record = self._record(command, code, output.splitlines(), prompt_id, now_utc)
        return {**record, "printed_code": True}

    def _record(
        self,
        command: str,
        exit_code: int | None,
        lines: Sequence[str],
        prompt_id: str | None,
        now_utc: datetime,
    ) -> dict[str, Any]:
        output, withheld = self.clean_output(lines)
        return {
            "prompt_id": prompt_id,
            "command": _cut(command, self.limits.command_max_chars),
            "exit_code": exit_code,
            "output": output,
            "output_withheld": withheld,
            "when_utc": f"{now_utc:%Y-%m-%dT%H:%M:%SZ}",
            "after": [],
        }

    def added(self, records: Sequence[dict[str, Any]], new: dict[str, Any]) -> list[Any]:
        """The records with `new` added, keeping only the latest `max_pending`."""
        return [*records, new][-self.limits.max_pending :]

    def followed(
        self, records: Sequence[dict[str, Any]], prompt_id: str | None, command: str
    ) -> list[dict[str, Any]]:
        """The records with a successful `command` noted after each failure of the same turn.
        One that may hold a secret isn't shown, but it still ran: a later rerun proves nothing."""
        if self.scanner.scan_text(command, "command"):
            return self.edited(records, prompt_id)
        shown = _cut(command, self.limits.command_max_chars)
        return [self._noted(r, prompt_id, shown) for r in records]

    def _noted(self, r: dict[str, Any], prompt_id: str | None, shown: str) -> dict[str, Any]:
        after = list(r.get("after") or [])
        if r.get("prompt_id") != prompt_id or len(after) >= self.limits.commands_after:
            return r
        # Run again straight away, with nothing run or edited in between: intermittent? Any
        # command in between may have been the fix, even one that only wrote ignored files
        # (`npm run gen`, `cp .env.example .env`), which git can't show (node-light.md, Bug 1).
        rerun = bare(shown) == bare(str(r.get("command")))
        if rerun and not after and not r.get("edited_after"):
            r = {**r, "rerun_passed": True}
        return r if shown in after else {**r, "after": [*after, shown]}

    @staticmethod
    def edited(records: Sequence[dict[str, Any]], prompt_id: str | None) -> list[dict[str, Any]]:
        """Something may have changed this turn (a file edited, a command we can't show ran): a
        later identical rerun proves nothing by itself."""
        return [
            {**r, "edited_after": True} if r.get("prompt_id") == prompt_id else r for r in records
        ]


def _cut(text: str, max_chars: int) -> str:
    return text if len(text) <= max_chars else text[: max_chars - 1] + "…"
