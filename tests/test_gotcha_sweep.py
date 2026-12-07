"""The gotcha sweep levels (settings `[gotchas] sweep`): which turns get the narrow question."""

from __future__ import annotations

import io
import json
import subprocess
from pathlib import Path
from typing import Any

import pytest

from nsit import cli
from nsit.init_command import CLAUDE_MD_BODY, settings_template

SESSION = "sweep-test"


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "repo"
    subprocess.run(["git", "init", "-q", str(path)], check=True)
    (path / ".memory").mkdir()
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    return path


def level(repo: Path, sweep: str, long_turn: int = 3) -> None:
    (repo / ".memory" / "settings.toml").write_text(
        f'[gotchas]\nsweep = "{sweep}"\nlong_turn_tool_calls = {long_turn}\n'
    )


def run(repo: Path, event: str, payload: dict[str, Any]) -> dict[str, Any]:
    stdin = json.dumps({"session_id": SESSION, "cwd": str(repo), **payload})
    out = io.StringIO()
    assert cli.main(["hook", event], stdin=io.StringIO(stdin), out=out, cwd=repo) == 0
    answer: dict[str, Any] = json.loads(out.getvalue() or "{}")
    return answer


def bash(repo: Path, command: str = "ls", times: int = 1) -> None:
    for _ in range(times):
        run(repo, "post-tool-use", {"tool_name": "Bash", "tool_input": {"command": command}})


def edit(repo: Path) -> None:
    payload = {"tool_name": "Edit", "tool_input": {"file_path": str(repo / "a.cs")}}
    run(repo, "post-tool-use", payload)


def stop(repo: Path, active: bool = False) -> dict[str, Any]:
    return run(repo, "stop", {"stop_hook_active": active})


def asked(answer: dict[str, Any]) -> bool:
    return "**confirm** a gotcha" in str(answer.get("reason", ""))


def test_the_default_asks_nothing_and_writes_nothing(repo: Path, tmp_path: Path) -> None:
    bash(repo, times=20)
    assert not list((tmp_path / "state").rglob(f"session-{SESSION}.json"))  # no write per call
    assert stop(repo) == {}


def test_long_turns_asks_only_from_the_threshold(repo: Path) -> None:
    level(repo, "long_turns")
    bash(repo, times=2)
    assert stop(repo) == {}
    bash(repo, times=2)
    edit(repo)
    assert asked(stop(repo))


def test_all_turns_asks_after_one_call_and_not_after_none(repo: Path) -> None:
    level(repo, "all_turns")
    assert stop(repo) == {}  # a turn with no tool calls: just talk
    edit(repo)
    assert asked(stop(repo))


def test_the_count_starts_again_each_turn(repo: Path) -> None:
    level(repo, "long_turns")
    bash(repo, times=2)
    assert stop(repo) == {}
    bash(repo, times=2)  # 2, not 4
    assert stop(repo) == {}


def test_the_loop_guard_still_clears_the_count(repo: Path) -> None:
    level(repo, "all_turns")
    edit(repo)
    assert stop(repo, active=True) == {}  # Claude is finishing after an earlier block
    assert stop(repo) == {}  # nothing carried over


def test_recording_an_agreed_rule_is_not_counted(repo: Path) -> None:
    level(repo, "all_turns")
    bash(repo, "mem add --kind gotcha <<'EOF'")
    bash(repo, "mem list && mem show x")
    assert stop(repo) == {}


@pytest.mark.parametrize("command", ["cat a.txt; mem list", "mem list && make", "ls | mem show"])
def test_a_chain_with_work_besides_mem_is_counted(repo: Path, command: str) -> None:
    level(repo, "all_turns")
    bash(repo, command)
    assert asked(stop(repo))


def test_a_failure_sweep_takes_the_place_of_the_question(repo: Path) -> None:
    level(repo, "all_turns")
    failure = {"tool_name": "Bash", "tool_input": {"command": "make"}, "error": "Exit code 2\nx"}
    run(repo, "post-tool-use-failure", failure)
    bash(repo, "make all")
    reason = stop(repo)["reason"]
    assert "these commands failed this turn" in reason
    assert "**confirm** a gotcha" not in reason  # one question about lasting causes, not two


def test_the_question_is_narrow_not_a_search(repo: Path) -> None:
    level(repo, "all_turns")
    edit(repo)
    reason = stop(repo)["reason"]
    for phrase in (
        "on most turns the answer is no",
        "name the evidence",
        "A guess, a cause you didn't confirm",
        "Don't investigate anything now",
        "propose that one gotcha",
    ):
        assert phrase in reason, phrase


def test_the_settings_file_and_claude_md_say_it() -> None:
    assert '# sweep = "failures"  # one of: failures, long_turns, all_turns' in settings_template()
    assert "When you confirm a gotcha" in CLAUDE_MD_BODY
    assert "not followed by `; echo $?`" in CLAUDE_MD_BODY  # hides a failure, like a pipe
