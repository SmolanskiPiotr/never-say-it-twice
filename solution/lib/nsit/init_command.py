"""`mem init`: set a repo up for the memory. Safe to run again at any time.

It creates `.memory/` with a `settings.toml` that lists every default (commented out) and a
`.gitignore` for the lock file. It writes one managed block into CLAUDE.md (a pointer to the
memory, never the memory itself) and one into `.gitattributes` (merge=union for the rule files).
Text outside the managed blocks is never touched, and an existing settings.toml is kept as it is.
"""

from __future__ import annotations

import argparse
import dataclasses
from pathlib import Path
from typing import Any

from nsit.commands import EXIT_OK, EXIT_REFUSED, Context, Streams, open_context
from nsit.core import managed, texts
from nsit.core.managed import Markers
from nsit.core.model import Kind
from nsit.core.settings import SETTINGS_FILE, Settings
from nsit.core.tomlwrite import render_value
from nsit.io.files import LockTimeout, atomic_write, locked, read_text
from nsit.io.store import LOCK_NAME, MEMORY_DIR

CLAUDE_MD = "CLAUDE.md"
GITATTRIBUTES = ".gitattributes"
GITIGNORE = ".gitignore"

CLAUDE_MD_BODY = """\
## Project memory (never-say-it-twice)

This project keeps agreed rules in `.memory/`: why each exists, who said it, and where it applies.
The plugin brings each rule up when it matters, so there is no need to read those files.
To add, change or remove a rule, propose it to the person first, then use `mem`. `/mem` shows the
status."""

SETTINGS_HEADER = """\
# never-say-it-twice settings, shared by the team through git.
# Every value below is the built-in default, commented out. To change one, remove the "# " in
# front of it and edit the value. Numbers must be whole and at least 1.
"""


def settings_template() -> str:
    """settings.toml with every default listed, commented out, in its section."""
    parts = [SETTINGS_HEADER]
    for section in dataclasses.fields(Settings):
        values: Any = getattr(Settings(), section.name)
        parts.append(f"\n[{section.name}]\n")
        for item in dataclasses.fields(values):
            value = getattr(values, item.name)
            shown = list(value) if isinstance(value, tuple) else value
            parts.append(f"# {item.name} = {render_value(shown)}\n")
    return "".join(parts)


def gitattributes_body() -> str:
    return "\n".join(f"{MEMORY_DIR}/{kind.file_name} merge=union" for kind in Kind)


def gitignore_body() -> str:
    return f"{LOCK_NAME}\n.*.tmp"


def init(args: argparse.Namespace, io: Streams, cwd: Path) -> int:
    ctx = open_context(cwd, io.err)
    if ctx is None:
        return EXIT_REFUSED
    memory = ctx.root / MEMORY_DIR
    created_dir = not memory.is_dir()
    memory.mkdir(exist_ok=True)
    actions = [(f"{MEMORY_DIR}/", "created" if created_dir else "already there")]
    try:
        with locked(memory / LOCK_NAME, ctx.settings.state.lock_timeout_s):
            actions.append(_settings(memory / SETTINGS_FILE, ctx.root))
            actions.append(_block(memory / GITIGNORE, managed.HASH_COMMENT, gitignore_body(), ctx))
            actions.append(_block(ctx.root / CLAUDE_MD, managed.MARKDOWN, CLAUDE_MD_BODY, ctx))
            actions.append(
                _block(ctx.root / GITATTRIBUTES, managed.HASH_COMMENT, gitattributes_body(), ctx)
            )
    except LockTimeout:
        io.err.write(texts.busy())
        return EXIT_REFUSED
    io.out.write(texts.init_report(actions))
    return EXIT_REFUSED if any(what.startswith("not changed") for _, what in actions) else EXIT_OK


def _settings(path: Path, root: Path) -> tuple[str, str]:
    name = str(path.relative_to(root))
    if path.exists():
        return name, "kept as it is"
    atomic_write(path, settings_template())
    return name, "created, with every default listed"


def _block(path: Path, markers: Markers, body: str, ctx: Context) -> tuple[str, str]:
    name = str(path.relative_to(ctx.root))
    old = read_text(path)
    new, problem = managed.upsert(old, markers, body)
    if new is None:
        return name, f"not changed: {problem}"
    if new == old:
        return name, "already up to date"
    atomic_write(path, new)
    return name, "updated (managed block only)" if old else "created"
