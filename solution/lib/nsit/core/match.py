"""Matching rules to what Claude touches: paths, file text and commands. Knows no programming
language.

Globs use repo-relative POSIX paths:
- `*` matches within one folder, `?` one character, `[abc]` a set;
- `**` matches any number of folders (`migrations/**`, `src/**/*.cs`);
- a pattern without a `/` matches the file name in any folder (`*.sql`), like .gitignore.
Content regexes are searched in the file's text, line anchors (`^`, `$`) working per line.
Command regexes are searched in the whole command, in each command of its chain and in each of
its pipelines (core/shell.py: quotes and here-document bodies don't split), so `^dotnet build`
also matches `cd src && dotnet build`, and a rule about a pipe sees `cd x && npm test | tail`.
Quoted arguments are blanked first, so `git commit -m "fix pytest"` doesn't run `pytest`; a
script given to `bash -c` or `eval` is read as commands.
"""

from __future__ import annotations

import functools
import hashlib
import re
from pathlib import Path, PurePosixPath
from typing import Callable, Iterable

from nsit.core import shell
from nsit.core.model import Entry, Strength
from nsit.core.shell import bare_command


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


def for_file(entries: Iterable[Entry], path: str, text: str, committed: bool = True) -> list[Entry]:
    """The entries that apply to the file at `path` (repo-relative) with this `text`.
    `committed`: whether the file is in HEAD (for `committed_only` scopes)."""
    return [e for e in entries if _scoped(e, path, text, committed)]


def _scoped(entry: Entry, path: str, text: str, committed: bool) -> bool:
    """Whether the file is in the entry's scope. Paths and content together mean both: the
    paths say where, the content says what ("no System.out in service/"). Either alone is
    enough by itself. A `committed_only` scope leaves out files not in HEAD yet."""
    if entry.scope.committed_only and not committed:
        return False
    globs, contents = entry.path_globs(), entry.content_patterns()
    in_paths = any(glob_matches(g, path) for g in globs)
    holds = any(content_matches(c, text) for c in contents)
    if globs and contents:
        return in_paths and holds
    return in_paths or holds


def blocks_for_file(
    entries: Iterable[Entry], path: str, new_text: str, committed: bool = True
) -> list[Entry]:
    """Block rules that refuse writing `new_text` to `path`: by path, or by the new text only (a
    rule against writing X mustn't stop every edit of a file that already holds X), or, with
    both, the new text in those paths. A `committed_only` block passes a new file."""
    return [
        e for e in entries if e.strength is Strength.BLOCK and _scoped(e, path, new_text, committed)
    ]


def for_command(entries: Iterable[Entry], command: str) -> list[Entry]:
    """The entries whose `command_regex` matches the command, or any command in its chain, as
    written or without what stands in front of it (`bare_command`)."""
    return [e for e in entries if command_matches(e.command_pattern(), command)]


def command_matches(pattern: str | None, command: str) -> bool:
    if pattern is None:
        return False
    return any(_both(pattern, view) for view in command_views(pattern, command))


def _both(pattern: str, view: tuple[str, str]) -> bool:
    return all(re.search(pattern, text) for text in view)


# `NAME=` in a pattern, not after a `-` (`--db=`) or inside a `(?P=name)` back-reference.
_ASSIGNMENT_IN_PATTERN = re.compile(r"(?<![\w-])[A-Za-z_]\w*=")
# A pattern naming a quote is about quoted text (a commit message's form, say).
_QUOTE_IN_PATTERN = re.compile(r"['\"]|\\x2[27]")


def command_views(pattern: str, command: str) -> list[tuple[str, str]]:
    """What `pattern` is matched against, as pairs: a text as written, and the same text with its
    quoted arguments blanked (`shell.blank_quotes`). A pattern matches a view only if it matches
    both, so quoted text can take a match away but never add one: `git commit -m "fix pytest"`
    doesn't run `pytest` (docs/trials/python-loop-10.md, Bug 2), and `java "-Dclock=fixed"`
    still carries its fix (docs/trials/java-loop-11.md, Bug 2). A pattern that names a quote is
    about quoted text, so both texts are as written.

    The texts: the command (without here-document bodies), each command of its chain and each
    pipeline, as written and without what stands in front of it (`bare_command`), plus the
    scripts it runs through `bash -c` or `eval`. As written, a command also carries what earlier
    commands of the chain exported (`export TZ=UTC && mvn test` is `TZ=UTC mvn test`).

    A pattern that names an assignment (`TZ=UTC`) is about that prefix, so it sees the commands
    only as written: the bare text has lost the prefix, and `^(?!.*TZ=UTC)…` would match the
    very command it asks for (docs/trials/python-medium.md, Bug 2)."""
    bare = not _ASSIGNMENT_IN_PATTERN.search(pattern.replace("(?P=", ""))
    blank = not _QUOTE_IN_PATTERN.search(pattern)
    return [(t, shell.blank_quotes(t) if blank else t) for t in command_texts(command, bare)]


def command_texts(command: str, bare: bool = True) -> list[str]:
    """The command, each command of its chain and each pipeline, as written (with what the chain
    exported) and, if `bare`, also without what stands in front of each (`bare_command`); then
    the scripts run through `bash -c` or `eval`, read the same way."""
    chain = shell.split(command)
    piped = shell.pipelines(chain.parts)
    texts = [chain.text, *shell.with_exports(chain.parts), *piped]
    if bare:
        bare_texts = [bare_command(p.text) for p in chain.parts] + [bare_command(t) for t in piped]
        texts += bare_texts + [shell.by_name(t) for t in bare_texts]
    for part in chain.parts:
        for script in shell.inline_scripts(bare_command(part.text)):
            texts += command_texts(script, bare)
    return list(dict.fromkeys(texts))


def capture_words(text: str, keywords: Iterable[str]) -> list[str]:
    """The capture keywords that appear in `text` as whole words, ignoring case."""
    text = text.replace("\u2019", "'")  # typographic apostrophe (right single quote)
    found = []
    for word in keywords:
        if re.search(rf"(?<![\w']){re.escape(word.lower())}(?![\w'])", text.lower()):
            found.append(word)
    return found


# A command the person wrote in their message: an inline `code span`, or a line of a fenced block.
_FENCE = re.compile(r"```[^\n]*\n(.*?)```", re.DOTALL)
_SPAN = re.compile(r"`([^`\n]+)`")


def written_commands(prompt: str, keep: Callable[[str], bool]) -> list[str]:
    """Fingerprints of the commands the person wrote out in their message (code spans and the
    lines of fenced blocks), each with every command of its chain, as written and bare. Only
    hashes: the message itself is never kept, and a command `keep` refuses (one that may hold a
    secret: a short one could be guessed back from its hash) is left out."""
    found = [line for block in _FENCE.findall(prompt) for line in block.splitlines()]
    found += _SPAN.findall(_FENCE.sub("", prompt))
    texts = [t for command in found if keep(command) for t in command_texts(command)]
    texts += [shell.blank_quotes(t) for t in texts]
    return list(dict.fromkeys(command_print(t) for t in texts if t.strip()))


def command_print(command: str) -> str:
    """A command's fingerprint: its words, spacing ignored, hashed."""
    return hashlib.sha256(" ".join(command.split()).encode("utf-8")).hexdigest()


def requested(pattern: str | None, command: str, written: Iterable[str]) -> bool:
    """Whether the part of `command` that `pattern` matches is one the person wrote out."""
    if pattern is None:
        return False
    prints = set(written)
    return any(
        _both(pattern, view) and any(command_print(t) in prints for t in view)
        for view in command_views(pattern, command)
    )
