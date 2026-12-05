#!/usr/bin/env python3
"""Summarise scenario runs (scripts/scenarios/run) for a person to judge.

usage: summarise.py <runs-folder>   (each sub-folder is one run: <stack>-<scenario>)
Prints, per run and session: cost, turns, the shell commands Claude ran, which plugin prompts it
got at Stop, the mem commands it ran, and the end of its last message; then the memory and the
ledger the run ended with, and the diff. Judging is left to the reader: whether a rule was
followed is a question of meaning.
"""

from __future__ import annotations

import glob
import json
import os
import sys
from pathlib import Path

STOP_KINDS = {
    "failed this turn": "failure sweep",
    "message this turn said": "capture sweep",
    "**confirm** a gotcha": "gotcha question",
    "keeps coming back": "suspicion raised",
    "passed when simply run again": "suspicion offer",
}


def transcript(run: str, session_id: str) -> str | None:
    name = os.path.basename(run.rstrip("/"))
    pattern = f"~/.claude/projects/*-{name}-repo/{session_id}.jsonl"
    found = glob.glob(os.path.expanduser(pattern))
    return found[0] if found else None


def session(path: str) -> list[str]:
    lines = []
    for raw in Path(path).read_text(encoding="utf-8").splitlines():
        o = json.loads(raw)
        m = o.get("message") or {}
        if o.get("type") == "assistant":
            for c in m.get("content", []):
                if c.get("type") == "tool_use" and c["name"] == "Bash":
                    cmd = " ".join(c["input"].get("command", "").split())
                    tag = "mem" if cmd.startswith("mem ") or " mem " in cmd else "$"
                    lines.append(f"    {tag} {cmd[:140]}")
                elif c.get("type") == "tool_use" and c["name"] in ("Edit", "Write", "Skill"):
                    target = c["input"].get("file_path") or c["input"].get("skill") or ""
                    lines.append(f"    {c['name']} {os.path.basename(str(target))}")
        elif o.get("type") == "user" and isinstance(m.get("content"), str):
            text = m["content"]
            if text.startswith("Stop hook"):
                kinds = [k for marker, k in STOP_KINDS.items() if marker in text]
                lines.append(f"    STOP: {', '.join(kinds) or text[:80]}")
    return lines


def main(folder: str) -> None:
    for run in sorted(glob.glob(os.path.join(folder, "*/"))):
        print(f"\n## {os.path.basename(run.rstrip('/'))}")
        results = glob.glob(os.path.join(run, "s*.json"))
        for res in sorted(results, key=lambda p: int(p.split("/s")[-1][:-5])):
            try:
                meta = json.loads(Path(res).read_text(encoding="utf-8"))
            except ValueError:
                print(f"- {os.path.basename(res)}: no result")
                continue
            cost, turns = meta.get("total_cost_usd", 0), meta.get("num_turns")
            print(f"- {os.path.basename(res)[:-5]}: ${cost:.4f}, {turns} turns")
            path = transcript(run, meta.get("session_id", ""))
            for line in session(path) if path else ["    (no transcript)"]:
                print(line)
            last = " ".join(str(meta.get("result", "")).split())
            print(f"    END: {last[-400:]}")
        for name in ("memory.txt", "ledger.txt"):
            found = Path(run, name)
            text = found.read_text(encoding="utf-8") if found.exists() else ""
            print(f"  {name}: " + " | ".join(text.strip().splitlines()[:8]))
        diff = Path(run, "diff.txt")
        if diff.exists():
            changed = diff.read_text(encoding="utf-8").splitlines()
            body = [ln for ln in changed if ln[:1] in "+-" and not ln.startswith(("+++", "---"))]
            print("  diff: " + str(len(body)) + " changed lines")
            for ln in body[:30]:
                print("    " + ln[:140])


if __name__ == "__main__":
    main(sys.argv[1])
