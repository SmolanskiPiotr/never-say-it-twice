"""`mem init`: set a repo up for the memory. Safe to run again at any time.

It creates `.memory/` with a `settings.toml` that lists every default (commented out) and a
`.gitignore` for the lock file. It writes one managed block into CLAUDE.md (a pointer to the
memory, never the memory itself). Text outside the managed blocks is never touched, and an
existing settings.toml is kept as it is.

Earlier versions also wrote `merge=union` for the rule files into `.gitattributes`. That breaks
rule files: union joins two branches' changes line by line, and rules share lines (`said_by`,
`scope`, …), so it interleaves them into invalid TOML even when both branches only add rules.
`mem init` now removes that block; git then shows a normal conflict, loud at merge time.
"""

from __future__ import annotations

import argparse
import dataclasses
from pathlib import Path
from typing import Any

from nsit.commands import EXIT_OK, EXIT_REFUSED, Context, Streams, open_context
from nsit.core import managed, texts
from nsit.core.managed import Markers
from nsit.core.settings import CHOICES, SETTINGS_FILE, Settings
from nsit.core.tomlwrite import render_value
from nsit.io.files import LockTimeout, atomic_write, locked, read_text
from nsit.io.store import LOCK_NAME, MEMORY_DIR

CLAUDE_MD = "CLAUDE.md"
GITATTRIBUTES = ".gitattributes"
GITIGNORE = ".gitignore"

CLAUDE_MD_BODY = """\
## Project memory (never-say-it-twice)

If `mem` is not on PATH, this plugin isn't installed for you: ignore the rest of this section, and
don't look for it or install it.

This project keeps agreed rules in `.memory/`: why each exists, who said it, and where it applies.
The plugin brings each rule up when it matters, so there is no need to read those files.
To add, change or remove a rule, propose it to the person first, then use `mem`. `/mem` shows the
status. When you confirm a gotcha (a non-obvious quirk of this environment that will bite again,
every time or only sometimes), propose it then, with the mem skill. Run builds and tests as plain
commands, not piped into `tail` or `head` and not followed by `; echo $?`: either one makes a
failed command look like a success, so nothing can be learned from it."""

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
            choices = CHOICES.get(f"{section.name}.{item.name}")
            hint = f"  # one of: {', '.join(choices)}" if choices else ""
            parts.append(f"# {item.name} = {render_value(shown)}{hint}\n")
    return "".join(parts)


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
            actions.extend(_old_union_block(ctx.root / GITATTRIBUTES, ctx))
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


def _old_union_block(path: Path, ctx: Context) -> list[tuple[str, str]]:
    """Remove the merge=union block an earlier version wrote; nothing to report if there's none."""
    name = str(path.relative_to(ctx.root))
    old = read_text(path)
    new, problem = managed.removed(old, managed.HASH_COMMENT)
    if new is None:
        return [(name, f"not changed: {problem}")]
    if new == old:
        return []
    if new.strip():
        atomic_write(path, new)
    else:
        path.unlink()
    return [(name, "removed the old merge=union block (it broke rule files on merge); commit it")]


def has_union_block(root: Path) -> bool:
    text = read_text(root / GITATTRIBUTES)
    return managed.HASH_COMMENT.start in text and "merge=union" in text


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
