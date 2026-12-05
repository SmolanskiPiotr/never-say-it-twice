"""Commands that hide their exit code (`; echo "EXIT: $?"`, a pipe with PIPESTATUS) but print it:
read as the failures they were (docs/rnd/masked-exit-codes.md)."""

from __future__ import annotations

import io
import json
import subprocess
from pathlib import Path
from typing import Any

import pytest

from nsit import cli
from nsit.core.failures import bare, printed_exit_code

SESSION = "printed-test"


@pytest.mark.parametrize(
    ("command", "output", "code"),
    [
        ('./build.sh; echo "EXIT: $?"', "Build ok\npost-build: missing\nEXIT: 1\n", 1),
        ('./build.sh; echo "BUILD EXIT: $?"', "BUILD EXIT: 0\n", None),
        ('./x.sh 2>&1 | tail -40; echo "BUILD_EXIT=${PIPESTATUS[0]}"', "…\nBUILD_EXIT=2", 2),
        ('ls && ./run-test.sh; echo "EXIT CODE: $?"', "x: not found\nEXIT CODE: 127\n", 127),
        (
            './b.sh; echo "build exit: $?"; ./t.sh; echo "test exit: $?"',
            "build exit: 0\ntest exit: 1",
            1,
        ),
        ("curl -s localhost/health", "Status: 404\n", None),  # prints no code of its own
        ('./build.sh; echo "done $?"', "Build ok\ndone 0\n", None),
        ('./build.sh; echo "EXIT: $?"', "Errors: 3 of 40 files\nEXIT: 0\n", None),
    ],
)
def test_the_code_a_command_printed(command: str, output: str, code: int | None) -> None:
    assert printed_exit_code(output, command) == code


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "repo"
    subprocess.run(["git", "init", "-q", str(path)], check=True)
    (path / ".memory").mkdir()
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    return path


def hook(repo: Path, event: str, payload: dict[str, Any]) -> dict[str, Any]:
    stdin = json.dumps({"session_id": SESSION, "prompt_id": "p", "cwd": str(repo), **payload})
    out = io.StringIO()
    assert cli.main(["hook", event], stdin=io.StringIO(stdin), out=out, cwd=repo) == 0
    answer: dict[str, Any] = json.loads(out.getvalue() or "{}")
    return answer


def ran(repo: Path, command: str, stdout: str) -> None:
    payload = {
        "tool_name": "Bash",
        "tool_input": {"command": command},
        "tool_response": {"stdout": stdout, "stderr": ""},
    }
    hook(repo, "post-tool-use", payload)


def stop(repo: Path) -> str:
    return str(hook(repo, "stop", {"stop_hook_active": False}).get("reason", ""))


def test_a_printed_failure_reaches_the_sweep(repo: Path) -> None:
    ran(repo, './build.sh; echo "EXIT: $?"', "post-build: out/logo.svg is missing\nEXIT: 1\n")
    ran(repo, "./build.sh", "post-build: assets copied")
    reason = stop(repo)
    assert '`./build.sh; echo "EXIT: $?"` (exit 1)' in reason
    assert "the shell said it succeeded, but the command printed this exit code" in reason
    assert "post-build: out/logo.svg is missing" in reason


def test_a_printed_zero_is_a_success(repo: Path) -> None:
    ran(repo, './build.sh; echo "EXIT: $?"', "EXIT: 0\n")
    ran(repo, "./build.sh", "ok")
    assert stop(repo) == ""


def test_mem_output_is_never_read(repo: Path) -> None:
    ran(repo, "mem add --kind gotcha <<'EOF'\nx\nEOF\necho \"add exit=$?\"", "add exit=1\n")
    ran(repo, "./build.sh", "ok")
    assert stop(repo) == ""


def test_a_printed_failure_is_not_a_clean_run_for_the_ledger(repo: Path) -> None:
    race = 'id = "race"\ntext = "Steps race."\ncommand_regex = \'^\\./build\\.sh\'\n'
    cli.main(["suspect"], stdin=io.StringIO(race), out=io.StringIO(), cwd=repo)
    ran(repo, './build.sh; echo "EXIT: $?"', "EXIT: 1\n")
    out = io.StringIO()
    cli.main(["suspicions"], out=out, cwd=repo)
    assert "[race] score 5:" in out.getvalue()  # not counted down


@pytest.mark.parametrize(
    ("first", "second"),
    [
        ('./build.sh 2>&1; echo "BUILD EXIT: $?"', "./build.sh"),
        ('./build.sh 2>&1 | tail -40; echo "E=${PIPESTATUS[0]}"', "./build.sh"),
        ("./build.sh | head -n 5", "./build.sh"),
    ],
)
def test_a_rerun_without_the_wrapper_is_the_same_command(first: str, second: str) -> None:
    assert bare(first) == bare(second)


def test_different_commands_stay_different() -> None:
    assert bare("./build.sh; ./run-tests.sh") != bare("./build.sh")
    assert bare("git log | grep x") == "git log | grep x"


def test_a_rerun_without_the_wrapper_counts_as_passed_unchanged(repo: Path) -> None:
    ran(repo, './build.sh 2>&1; echo "BUILD EXIT: $?"', "stamp: resource busy\nBUILD EXIT: 3\n")
    ran(repo, "./build.sh", "stamp: version stamped")
    reason = stop(repo)
    assert "passed when run again unchanged" in reason
    assert "it is a suspicion, not a gotcha" in reason
