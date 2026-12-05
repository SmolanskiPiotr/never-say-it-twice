"""The `mem` command line. Subcommands are added step by step (docs/plan.md)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import TextIO

from nsit import (
    commands,
    doctor_command,
    init_command,
    read_commands,
    suspect_command,
    trust_command,
)
from nsit.core.model import Kind
from nsit.hooks import events, runner

EXIT_OK = commands.EXIT_OK
EXIT_REFUSED = commands.EXIT_REFUSED
EXIT_USAGE = commands.EXIT_USAGE
EXIT_INTERNAL = 3

# solution/lib/nsit/cli.py -> solution/
PLUGIN_ROOT = Path(__file__).resolve().parents[2]
MANIFEST = PLUGIN_ROOT / ".claude-plugin" / "plugin.json"
KINDS = [kind.value for kind in Kind]


def plugin_version(manifest: Path = MANIFEST) -> str:
    """The version from plugin.json, the one place it is written down."""
    data = json.loads(manifest.read_text(encoding="utf-8"))
    version = data.get("version") if isinstance(data, dict) else None
    if not isinstance(version, str):
        raise TypeError(f"{manifest} has no version string")
    return version


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="mem",
        description="never-say-it-twice: a project memory for Claude Code.",
    )
    parser.add_argument("--version", action="store_true", help="print the plugin version")
    sub = parser.add_subparsers(dest="command")

    add = sub.add_parser("add", help="add an entry (TOML on stdin)")
    add.add_argument("--kind", required=True, type=str.lower, choices=KINDS)
    _gate_options(add)
    add.add_argument(
        "--different-because",
        metavar="HOW",
        help="add even though similar entries exist, saying how this one differs",
    )

    replace = sub.add_parser(
        "replace",
        help=(
            "replace an entry with the same id, merge others into it, or rename it (TOML on stdin)"
        ),
    )
    replace.add_argument("--kind", type=str.lower, choices=KINDS, help="if the id is in two files")
    replace.add_argument(
        "--merged-from",
        metavar="ID",
        action="append",
        help=(
            "a rule this one now covers: removed, its history kept here; no flip counted, "
            "source kept"
        ),
    )
    replace.add_argument(
        "--renamed-from",
        metavar="OLD_ID",
        help=(
            "the rule's id until now, when the person wants a new one (the id is in the entry): "
            "replaced in place, its history kept; works with --merged-from"
        ),
    )
    replace.add_argument(
        "--widened",
        action="store_true",
        help=(
            "the rule stands: the new text adds to the old or fixes a detail that was wrong; "
            "no flip counted, source kept. Not for a part that no longer holds"
        ),
    )
    _gate_options(replace)

    sub.add_parser("status", help="counts per kind and problems (the default)")
    history = sub.add_parser("history", help="one rule's git history, with each change")
    history.add_argument("id")
    history.add_argument("--kind", type=str.lower, choices=KINDS, help="if the id is in two files")
    sub.add_parser("doctor", help="look over the whole memory; proposes fixes, changes nothing")
    listing = sub.add_parser("list", help="one line per entry")
    listing.add_argument("--kind", type=str.lower, choices=KINDS)
    listing.add_argument("--full", action="store_true", help="also why, who and when")
    show = sub.add_parser("show", help="one entry exactly as stored")
    show.add_argument("id")
    sub.add_parser("init", help="set this repo up: .memory/, CLAUDE.md block, .gitattributes")

    hook = sub.add_parser("hook", help="run by Claude Code's hooks, not by people")
    hook.add_argument("event", choices=sorted(events.EVENTS))

    trust = sub.add_parser("trust", help="approve a check script on this machine (people only)")
    trust.add_argument("check", nargs="?", help="the script, e.g. .memory/checks/<id>.py")

    suspect = sub.add_parser(
        "suspect", help="note an intermittent failure in the local ledger (TOML on stdin)"
    )
    settle = suspect.add_mutually_exclusive_group()
    settle.add_argument("--dismiss", metavar="ID", help="the person said not now")
    settle.add_argument("--drop", metavar="ID", help="settled: a gotcha now, or nothing")
    sub.add_parser("suspicions", help="the intermittent failures being watched on this machine")

    forget = sub.add_parser("forget", help="remove an entry")
    forget.add_argument("id")
    forget.add_argument("--kind", type=str.lower, choices=KINDS, help="if the id is in two files")
    return parser


def _gate_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--secret-reviewed",
        metavar="WHY",
        help="after reading fields that mention secret words: why they hold no secret",
    )


COMMANDS = {
    "add": commands.add,
    "replace": commands.replace,
    "forget": commands.forget,
    "status": read_commands.status,
    "list": read_commands.list_entries,
    "show": read_commands.show,
    "init": init_command.init,
    "hook": runner.run,
    "trust": trust_command.run,
    "doctor": doctor_command.run,
    "history": read_commands.history,
    "suspect": suspect_command.suspect,
    "suspicions": suspect_command.list_them,
}
READS_STDIN = frozenset({"add", "replace", "hook", "suspect"})


def _is_terminal(stream: TextIO) -> bool:
    try:
        return stream.isatty()
    except (OSError, ValueError):  # closed or detached
        return False


def main(
    argv: list[str],
    stdin: TextIO | None = None,
    out: TextIO | None = None,
    err: TextIO | None = None,
    cwd: Path | None = None,
) -> int:
    out = out or sys.stdout
    err = err or sys.stderr
    if argv and argv[0].lower() in COMMANDS:
        argv = [argv[0].lower(), *argv[1:]]  # "/mem Add" arrives as typed
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.version:
        out.write(f"never-say-it-twice {plugin_version()}\n")
        return EXIT_OK
    command = args.command or "status"  # plain `mem` (and `/mem`) shows the status
    source = stdin or sys.stdin
    stdin_text = source.read() if command in READS_STDIN else ""
    terminal = source if command not in READS_STDIN and _is_terminal(source) else None
    streams = commands.Streams(stdin_text, out, err, terminal)
    return COMMANDS[command](args, streams, cwd or Path.cwd())
