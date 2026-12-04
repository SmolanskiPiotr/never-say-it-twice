"""Probe hook: append the hook's stdin payload to probe-log.jsonl in the project folder.

With --message it also prints a systemMessage, to see where (and whether) the user sees it.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path


def main() -> int:
    payload = json.load(sys.stdin)
    log = Path(os.environ.get("CLAUDE_PROJECT_DIR", ".")) / "probe-log.jsonl"
    with log.open("a", encoding="utf-8") as f:
        f.write(json.dumps(payload) + "\n")
    if "--message" in sys.argv[1:]:
        event = payload.get("hook_event_name", "?")
        print(json.dumps({"systemMessage": f"PROBE systemMessage from {event}"}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
