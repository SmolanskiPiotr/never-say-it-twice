"""`mem trust`: approve check scripts on this machine, or list them with their state.

Meant for the person, in their own terminal: PreToolUse refuses it when Claude runs it, so
approving stays a human decision (docs/design-notes.md, "Guardrail: check scripts").
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path

from nsit.commands import EXIT_OK, EXIT_REFUSED, Context, Streams, open_context
from nsit.core import texts
from nsit.core.validate import is_check_path
from nsit.io import git, state, trust

# bin/mem of this copy of the plugin: the person runs it by full path, since only Claude's Bash
# tool has the plugin's bin/ on its PATH.
MEM_BIN = Path(__file__).resolve().parents[2] / "bin" / "mem"


def command_for(check: str) -> str:
    """The exact command the person runs to approve `check`."""
    return f"python3 {MEM_BIN} trust {check}"


def state_dir_of(ctx: Context) -> Path | None:
    common = git.common_dir(ctx.root, ctx.settings.git.timeout_s)
    return state.repo_state_dir(common, os.environ) if common else None


def checks_in_use(ctx: Context) -> list[str]:
    return sorted({e.check for kf in ctx.store.load_all() for e in kf.entries if e.check})


def run(args: argparse.Namespace, io: Streams, cwd: Path) -> int:
    ctx = open_context(cwd, io.err)
    if ctx is None:
        return EXIT_REFUSED
    folder = state_dir_of(ctx)
    if folder is None:
        io.err.write(texts.trust_no_state())
        return EXIT_REFUSED
    if not args.check:
        rows = [(c, trust.state_of(ctx.root, folder, c).value) for c in checks_in_use(ctx)]
        io.out.write(texts.trust_list(rows, command_for("<script>")))
        return EXIT_OK
    check = str(args.check).replace("\\", "/")
    check = check[2:] if check.startswith("./") else check  # str.removeprefix is 3.9+
    if not is_check_path(check):
        io.err.write(texts.trust_not_a_check(check))
        return EXIT_REFUSED
    sha256 = trust.digest(ctx.root / check)
    if sha256 is None:
        io.err.write(texts.trust_missing(check))
        return EXIT_REFUSED
    folder.mkdir(parents=True, exist_ok=True)
    trust.approve(folder, check, sha256, ctx.settings.state.lock_timeout_s)
    io.out.write(texts.trusted(check, sha256))
    return EXIT_OK
