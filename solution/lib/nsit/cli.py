"""The `mem` command line. Subcommands are added step by step (docs/plan.md)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

EXIT_OK = 0
EXIT_REFUSED = 1
EXIT_USAGE = 2
EXIT_INTERNAL = 3

# solution/lib/nsit/cli.py -> solution/
PLUGIN_ROOT = Path(__file__).resolve().parents[2]
MANIFEST = PLUGIN_ROOT / ".claude-plugin" / "plugin.json"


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
    return parser


def main(argv: list[str]) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.version:
        print(f"never-say-it-twice {plugin_version()}")
        return EXIT_OK
    parser.print_usage()
    return EXIT_USAGE
