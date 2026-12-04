"""Matching rules to what Claude touches: paths, file text and commands. Knows no programming
language.

Globs use repo-relative POSIX paths:
- `*` matches within one folder, `?` one character, `[abc]` a set;
- `**` matches any number of folders (`migrations/**`, `src/**/*.cs`);
- a pattern without a `/` matches the file name in any folder (`*.sql`), like .gitignore.
Content regexes are searched in the file's text, line anchors (`^`, `$`) working per line.
Command regexes are searched in the whole command and in each command of a chain, so
`^dotnet build` also matches `cd src && dotnet build`.
"""

from __future__ import annotations

import functools
import re
from pathlib import Path, PurePosixPath
from typing import Iterable

from nsit.core.model import Entry, TriggerKind


def relative(file_path: str, root: Path) -> str | None:
    """The path relative to the repo root, in POSIX form; None if it is outside the repo."""
    path = Path(file_path)
    if not path.is_absolute():
        path = root / path
    try:
        return PurePosixPath(path.resolve().relative_to(root.resolve())).as_posix()
    except ValueError:
        return None


@functools.lru_cache(maxsize=512)
def _glob_regex(pattern: str) -> re.Pattern[str]:
    out = []
    i = 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            out.append("(?:.*/)?")
            i += 3
        elif pattern.startswith("**", i):
            out.append(".*")
            i += 2
        elif pattern[i] == "*":
            out.append("[^/]*")
            i += 1
        elif pattern[i] == "?":
            out.append("[^/]")
            i += 1
        elif pattern[i] == "[" and "]" in pattern[i + 1 :]:
            end = pattern.index("]", i + 1)
            out.append("[" + pattern[i + 1 : end].replace("\\", "\\\\") + "]")
            i = end + 1
        else:
            out.append(re.escape(pattern[i]))
            i += 1
    return re.compile("".join(out))


def glob_matches(pattern: str, path: str) -> bool:
    target = path if "/" in pattern.rstrip("/") else PurePosixPath(path).name
    return _glob_regex(pattern.strip("/")).fullmatch(target) is not None


def content_matches(pattern: str, text: str) -> bool:
    return re.search(pattern, text, re.MULTILINE) is not None


def for_file(entries: Iterable[Entry], path: str, text: str) -> list[Entry]:
    """The entries that apply to the file at `path` (repo-relative) with this `text`."""
    return [e for e in entries if _applies(e, path, text)]


def _applies(entry: Entry, path: str, text: str) -> bool:
    if any(glob_matches(p, path) for p in entry.scope.paths):
        return True
    if entry.scope.content is not None and content_matches(entry.scope.content, text):
        return True
    trigger = entry.trigger
    if trigger is None:
        return False
    if trigger.kind is TriggerKind.PATH_GLOB:
        return glob_matches(trigger.pattern, path)
    if trigger.kind is TriggerKind.CONTENT_REGEX:
        return content_matches(trigger.pattern, text)
    return False


# Where one command of a chain ends: &&, ||, ;, |, & or a new line (quotes are not parsed).
COMMAND_SEPARATORS = re.compile(r"&&|\|\||[;|&\n]")


def command_parts(command: str) -> list[str]:
    """The commands in a chain (`cd src && dotnet build`), each stripped, empty ones dropped."""
    return [part.strip() for part in COMMAND_SEPARATORS.split(command) if part.strip()]


def for_command(entries: Iterable[Entry], command: str) -> list[Entry]:
    """The entries whose `command_regex` matches the command, or any command in its chain."""
    texts = [command, *command_parts(command)]
    return [
        e
        for e in entries
        if e.trigger is not None
        and e.trigger.kind is TriggerKind.COMMAND_REGEX
        and any(re.search(e.trigger.pattern, t) for t in texts)
    ]


def capture_words(text: str, keywords: Iterable[str]) -> list[str]:
    """The capture keywords that appear in `text` as whole words, ignoring case."""
    text = text.replace("\u2019", "'")  # typographic apostrophe (right single quote)
    found = []
    for word in keywords:
        if re.search(rf"(?<![\w']){re.escape(word.lower())}(?![\w'])", text.lower()):
            found.append(word)
    return found
