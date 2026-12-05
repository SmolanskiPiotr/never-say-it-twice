"""`mem trust`: approve check scripts on this machine, or list them with their state.

Meant for the person, in their own terminal: approving asks them to type "yes" there, which
Claude's Bash tool (no terminal) can't answer, and PreToolUse also refuses it when Claude runs
it. So approving stays a human decision (docs/design-notes.md, "Guardrail: check scripts";
the limits are in docs/code-review.md).
"""

from __future__ import annotations

import argparse
import shlex
from pathlib import Path

from nsit.commands import EXIT_OK, EXIT_REFUSED, Context, Streams, open_context, state_dir_of
from nsit.core import texts
from nsit.core.validate import is_check_path
from nsit.io import trust

# bin/mem of this copy of the plugin: the person runs it by full path, since only Claude's Bash
# tool has the plugin's bin/ on its PATH.
MEM_BIN = Path(__file__).resolve().parents[2] / "bin" / "mem"


CONFIRM_WORD = "yes"


def command_for(check: str) -> str:
    """The exact command the person runs to approve `check`. Quoted, though a valid check path
    holds no shell characters (validate.is_check_path): the person pastes it into a shell."""
    return f"python3 {shlex.quote(str(MEM_BIN))} trust {shlex.quote(check)}"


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
    return _approve(ctx, folder, check, io)


def _approve(ctx: Context, folder: Path, check: str, io: Streams) -> int:
    """Approve one check script, once the person has typed yes at their terminal."""
    sha256 = trust.digest(ctx.root / check)
    if sha256 is None:
        io.err.write(texts.trust_missing(check))
        return EXIT_REFUSED
    if io.terminal is None:  # Claude's Bash tool has no terminal; the person's shell does
        io.err.write(texts.trust_needs_terminal(command_for(check)))
        return EXIT_REFUSED
    io.out.write(texts.trust_confirm(check, sha256))
    io.out.flush()
    if io.terminal.readline().strip().lower() != CONFIRM_WORD:
        io.err.write(texts.trust_not_confirmed(check))
        return EXIT_REFUSED
    folder.mkdir(parents=True, exist_ok=True)
    trust.approve(folder, check, sha256, ctx.settings.state.lock_timeout_s)
    io.out.write(texts.trusted(check, sha256))
    return EXIT_OK
