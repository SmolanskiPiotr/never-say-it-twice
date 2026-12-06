"""No secret reaches the local state, whichever hook or command writes it.

The guard that stops the next new state key from forgetting the secret gate
(docs/consolidation-review.md, section 3): every hook event and `mem suspect` run on commands,
output and a prompt holding secrets, then every file in the state folder is read back.
"""

from __future__ import annotations

import io
import json
import subprocess
from pathlib import Path
from typing import Any

import pytest

from nsit import cli

SESSION = "state-secrets"
PROMPT = "p1"
# Built in pieces so the repo's own secret check doesn't flag this file.
TOKEN = "gh" + "p_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r8"  # hard tier
PASSWORD = "Sup3r" + "S3cret9x"  # only soft: next to a secret word
SECRETS = (TOKEN, PASSWORD)


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "repo"
    subprocess.run(["git", "init", "-q", str(path)], check=True)
    subprocess.run(["git", "config", "user.name", "Ann"], cwd=path, check=True)
    (path / ".memory").mkdir()
    (path / "a.txt").write_text("a\n")
    subprocess.run(["git", "add", "."], cwd=path, check=True)
    subprocess.run(["git", "commit", "-qm", "start"], cwd=path, check=True)
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    return path


def hook(repo: Path, event: str, payload: dict[str, Any]) -> None:
    stdin = json.dumps({"session_id": SESSION, "prompt_id": PROMPT, "cwd": str(repo), **payload})
    out = io.StringIO()
    assert cli.main(["hook", event], stdin=io.StringIO(stdin), out=out, cwd=repo) == 0


def bash(repo: Path, command: str, error: str | None = None, stdout: str = "") -> None:
    call = {"tool_name": "Bash", "tool_input": {"command": command}, "tool_use_id": command[:8]}
    hook(repo, "pre-tool-use", call)
    if error is None:
        hook(repo, "post-tool-use", {**call, "tool_response": {"stdout": stdout}})
    else:
        hook(repo, "post-tool-use-failure", {**call, "error": error})


def state_text(tmp_path: Path) -> str:
    files = [p for p in (tmp_path / "state").rglob("*") if p.is_file()]
    assert files, "nothing was written: the test would prove nothing"
    return "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in files)


def test_no_secret_reaches_the_local_state(repo: Path, tmp_path: Path) -> None:
    hook(repo, "session-start", {"source": "startup"})
    prompt = f"Always deploy with `deploy --token {TOKEN}`; my password is {PASSWORD}."
    hook(repo, "user-prompt-submit", {"prompt": prompt})
    # commands holding secrets: failing, passing, printing their own exit code
    bash(repo, f"deploy --token {TOKEN}", error="Exit code 1\nrefused")
    bash(repo, f"login --password {PASSWORD}", error="Exit code 1\nbad login")
    bash(repo, f"deploy --token {TOKEN}")
    bash(repo, f'login --password {PASSWORD}; echo "EXIT: $?"', stdout="no\nEXIT: 2\n")
    # ordinary commands whose output holds secrets
    error = f"Exit code 1\nusing token {TOKEN}\npassword: {PASSWORD}\nbuild failed"
    bash(repo, "./build.sh", error=error)
    bash(repo, "./build.sh", stdout=f"token {TOKEN}\n")
    bash(repo, 'make; echo "EXIT: $?"', stdout=f"password: {PASSWORD}\nEXIT: 2\n")
    before_stop = state_text(tmp_path)  # Stop takes the failure records
    assert "./build.sh" in before_stop  # the ordinary failure was recorded
    assert "build failed" in before_stop  # with its output lines that hold no secret
    hook(repo, "pre-compact", {"trigger": "auto"})
    hook(repo, "stop", {"stop_hook_active": False})
    # a suspicion Claude words with a secret in it is refused
    suspicion = f'id = "deploy-flake"\ntext = "deploy --token {TOKEN} fails sometimes"\n'
    code = cli.main(
        ["suspect"], stdin=io.StringIO(suspicion), out=io.StringIO(), err=io.StringIO(), cwd=repo
    )
    assert code == cli.EXIT_REFUSED

    for written in (before_stop, state_text(tmp_path)):
        for secret in SECRETS:
            assert secret not in written
