"""The `mem` command line. Subcommands are added step by step (docs/plan.md)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import TextIO

from nsit import commands
from nsit.core.model import Kind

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

    replace = sub.add_parser("replace", help="replace an entry with the same id (TOML on stdin)")
    replace.add_argument("--kind", type=str.lower, choices=KINDS, help="if the id is in two files")
    _gate_options(replace)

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


COMMANDS = {"add": commands.add, "replace": commands.replace, "forget": commands.forget}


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
    if args.command is None:
        parser.print_usage(out)
        return EXIT_USAGE
    stdin_text = "" if args.command == "forget" else (stdin or sys.stdin).read()
    streams = commands.Streams(stdin_text, out, err)
    return COMMANDS[args.command](args, streams, cwd or Path.cwd())
