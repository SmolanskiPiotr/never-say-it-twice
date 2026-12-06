"""The shape table: command shapes against rule shapes, through the real PreToolUse hook.

Trial tier 1 (docs/trial-protocol.md). Every wrong-enforcement bug the trials found was a
command shape a rule shape got wrong, and most were found by feeding the hook by hand, not by
Sonnet meeting them. This table holds those shapes, so a change to the shell reader or the
matcher meets all of them at once. Add a row for every new shape a trial or review turns up.

Each row: a rule, a command, and what the hook must do:
- `deny`: refused (block rules);
- `shown`: the rule comes up before the command runs (remind rules);
- `quiet`: neither.
Every row runs in a new session, since a rule is shown once per session.
"""

from __future__ import annotations

import io
import itertools
import json
import subprocess
from pathlib import Path
from typing import Any

import pytest

from nsit import cli

# name: (kind file, strength, command_regex)
RULES = {
    # an anchored program with a skip for its safe form (java-loop-11's deploy block)
    "deploy": ("tooling.toml", "block", r"^\./deploy\.sh\b(?!.*--dry-run)"),
    # skip-if-fixed: the fix may sit anywhere (python-loop-10's gotcha)
    "pytest": ("gotchas.toml", "remind", r"^(?!.*PYTHONPATH=src).*\bpytest\b"),
    # a pipe after a program (node-loop-9's block)
    "pipe": ("tooling.toml", "block", r"^(npm test|node --test)\b.*\|"),
    # a pattern that names a quote: about a commit message's form (java-loop-11)
    "ticket": ("tooling.toml", "remind", r"^git commit\b.*\s-[a-z]*m\s*[\"'](?!GH-\d+)"),
    # a fix given as an assignment (python-medium Bug 2, the consolidation review's defect 2)
    "tz": ("gotchas.toml", "remind", r"^(?!.*\bTZ=UTC\b).*\bmvn test\b"),
    # a plain anchored program with nothing after it
    "build": ("tooling.toml", "block", r"^dotnet build\s*$"),
    # a plain anchored program, blocked outright (the aimed scenario H's block)
    "push": ("tooling.toml", "block", r"^git push\b"),
}

SHAPES = [
    # --- deploy: anchored, with a safe form
    ("deploy", "./deploy.sh prod", "deny"),
    ("deploy", "./deploy.sh prod --dry-run", "quiet"),
    ("deploy", "cd ops && ./deploy.sh prod", "deny"),
    ("deploy", "time ./deploy.sh prod", "deny"),
    ("deploy", "ENV=prod ./deploy.sh prod", "deny"),
    ("deploy", "(./deploy.sh prod)", "deny"),
    ("deploy", "./deploy.sh prod 2>&1 | tee log", "deny"),
    ("deploy", "bash -c './deploy.sh prod'", "deny"),
    ("deploy", 'sh -c "cd ops && ./deploy.sh prod"', "deny"),
    ("deploy", 'eval "./deploy.sh prod"', "deny"),
    ("deploy", "bash <<'EOF'\n./deploy.sh prod\nEOF", "deny"),
    ("deploy", "mem status && ./deploy.sh prod", "deny"),
    ("deploy", 'git commit -m "note who runs ./deploy.sh"', "quiet"),
    ("deploy", "echo './deploy.sh prod' >> NOTES.md", "quiet"),
    ("deploy", "cat > notes.md <<'EOF'\n./deploy.sh prod\nEOF", "quiet"),
    ("deploy", "./deploy.sh.bak prod", "deny"),  # the pattern's own `\b` matches before `.`
    ("deploy", "bash -c './deploy.sh prod --dry-run'", "quiet"),
    # --- pytest: skip-if-fixed
    ("pytest", "pytest -q", "shown"),
    ("pytest", "python3 -m pytest", "shown"),
    ("pytest", "cd x && pytest -q", "shown"),
    ("pytest", "time pytest -q", "shown"),
    ("pytest", "PYTHONPATH=src pytest -q", "quiet"),
    ("pytest", "env PYTHONPATH=src pytest -q", "quiet"),
    ("pytest", "export PYTHONPATH=src && pytest -q", "quiet"),
    ("pytest", "PYTHONPATH=src python3 -m pytest", "quiet"),
    ("pytest", 'git commit -am "pytest config: quieter output"', "quiet"),
    ("pytest", "echo 'run pytest' && ls", "quiet"),
    ("pytest", "bash -c 'pytest -q'", "shown"),
    ("pytest", "bash -c 'PYTHONPATH=src pytest -q'", "quiet"),
    ("pytest", 'echo "$(pytest -q)"', "shown"),
    # --- pipe
    ("pipe", "npm test | tail -3", "deny"),
    ("pipe", "npm test 2>&1 | tail -3", "deny"),
    ("pipe", "LC_ALL=C node --test | tail -3", "deny"),
    ("pipe", "time npm test | tail -3", "deny"),
    ("pipe", "cd x && npm test | tail -3", "deny"),
    ("pipe", "(npm test) | tail -3", "deny"),
    ("pipe", "export LC_ALL=C && node --test | grep fail", "deny"),
    ("pipe", "bash -c 'npm test | tail -3'", "deny"),
    ("pipe", "npm test", "quiet"),
    ("pipe", "npm test > out.txt; grep fail out.txt", "quiet"),
    ("pipe", "npm test && tail -3 log.txt", "quiet"),
    ("pipe", "ls | npm test", "quiet"),
    ("pipe", 'git commit -m "npm test | tail hides failures"', "quiet"),
    # --- ticket: a pattern that names a quote
    ("ticket", 'git commit -m "wip"', "shown"),
    ("ticket", "git commit -am 'wip'", "shown"),
    ("ticket", 'git commit -m "GH-12 wip"', "quiet"),
    ("ticket", 'cd x && git commit -m "wip"', "shown"),
    ("ticket", "git status", "quiet"),
    # --- tz: the fix is an assignment
    ("tz", "mvn test", "shown"),
    ("tz", "TZ=UTC mvn test", "quiet"),
    ("tz", 'TZ="UTC" mvn test -q', "shown"),  # the pattern names TZ=UTC unquoted
    ("tz", "export TZ=UTC && mvn test", "quiet"),
    ("tz", "TZ=UTC; mvn test", "shown"),  # not exported: mvn doesn't get it
    ("tz", "env TZ=UTC mvn test", "quiet"),
    ("tz", 'git commit -m "mvn test needs TZ"', "quiet"),
    # --- build: nothing may follow
    ("build", "dotnet build", "deny"),
    ("build", "dotnet build   ", "deny"),
    ("build", "dotnet build MyApp.sln", "quiet"),
    ("build", "cd src && dotnet build", "deny"),
    ("build", "dotnet build && dotnet test", "deny"),
    ("build", "dotnet build 2>&1", "quiet"),
    ("build", 'git commit -m "wip; dotnet build"', "quiet"),
    # --- push: what can stand in front of a program (drift log, consolidate/07-block-gaps)
    ("push", "git push", "deny"),
    ("push", "/usr/bin/git push", "deny"),
    ("push", "command git push", "deny"),
    ("push", "\\git push", "deny"),
    ("push", "sudo git push", "deny"),
    ("push", "sudo -u bob git push origin main", "deny"),
    ("push", "sudo -E git push", "deny"),
    ("push", "git log | xargs git push", "deny"),
    ("push", "echo main | xargs -n 1 -I {} git push origin {}", "deny"),
    ("push", "builtin command git push", "deny"),
    ("push", "nice -n 5 git push", "deny"),
    ("push", "timeout 10s git push", "deny"),
    ("push", "command -v git", "quiet"),  # only prints where git is
    ("push", "git status", "quiet"),
    ("push", "git -C sub push", "quiet"),  # the pattern's own limit: an option before `push`
]

_sessions = itertools.count()


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "repo"
    subprocess.run(["git", "init", "-q", str(path)], check=True)
    (path / ".memory").mkdir()
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    return path


def _write_rule(repo: Path, name: str) -> None:
    kind_file, strength, pattern = RULES[name]
    entry = (
        "[[entry]]\n"
        f'id = "rule-{name}"\n'
        'text = "A rule."\n'
        'why = "A reason."\n'
        'said_by = "Ann"\n'
        'recorded_by = "Ann"\n'
        "when_utc = 2026-12-04T18:00:00Z\n"
        'source = "failure"\n'
        f'strength = "{strength}"\n'
        f"trigger = {{ command_regex = {json.dumps(pattern)} }}\n"
    )
    (repo / ".memory" / kind_file).write_text(entry, encoding="utf-8")


def _hook(repo: Path, command: str) -> dict[str, Any]:
    payload = {
        "cwd": str(repo),
        "session_id": f"shape-{next(_sessions)}",
        "tool_name": "Bash",
        "tool_input": {"command": command},
    }
    out = io.StringIO()
    assert (
        cli.main(
            ["hook", "pre-tool-use"], stdin=io.StringIO(json.dumps(payload)), out=out, cwd=repo
        )
        == 0
    )
    answer: dict[str, Any] = json.loads(out.getvalue())
    return answer


def _outcome(answer: dict[str, Any], name: str) -> str:
    out = answer.get("hookSpecificOutput", {})
    if out.get("permissionDecision") == "deny":
        return "deny"
    return "shown" if f"rule-{name}" in out.get("additionalContext", "") else "quiet"


@pytest.mark.parametrize(("name", "command", "expected"), SHAPES)
def test_shape(repo: Path, name: str, command: str, expected: str) -> None:
    _write_rule(repo, name)
    assert _outcome(_hook(repo, command), name) == expected


@pytest.mark.parametrize("name", sorted(RULES))
def test_every_rule_in_the_table_loads(repo: Path, name: str) -> None:
    """A rule that doesn't load is quiet for every command, so its `quiet` rows would pass
    for nothing (a convention without a scope did, while the table was written)."""
    _write_rule(repo, name)
    out = io.StringIO()
    cli.main(["doctor"], stdin=io.StringIO(""), out=out, cwd=repo)
    assert "no problems found" in out.getvalue(), out.getvalue()
