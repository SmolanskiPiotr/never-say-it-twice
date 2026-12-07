"""Recording failed commands and what succeeded after them, from recorded Claude Code payloads.

The two payloads in tests/payloads/ were recorded with the probe plugin on the fixture
(Claude Code 2.1.332): plain `dotnet build` failing with MSB1011, then `./build.sh` working.
"""

from __future__ import annotations

import io
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pytest

from nsit import cli
from nsit.core import failures
from nsit.core.secrets import Scanner
from nsit.core.settings import Failures
from nsit.hooks import events

PAYLOADS = Path(__file__).parent / "payloads"
FAILED = json.loads((PAYLOADS / "bash-failure-dotnet-build.json").read_text(encoding="utf-8"))
WORKED = json.loads((PAYLOADS / "bash-success-build-sh.json").read_text(encoding="utf-8"))
NOW = datetime(2026, 12, 4, 18, 30, tzinfo=timezone.utc)
FAKE_GITHUB_TOKEN = (
    "ghp_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r8"
)  # split so no scanner flags this file


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "repo"
    subprocess.run(["git", "init", "-q", str(path)], check=True)
    (path / ".memory").mkdir()
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    return path


def run(repo: Path, event: str, payload: dict[str, Any]) -> str:
    stdin = json.dumps({**payload, "cwd": str(repo)})
    out = io.StringIO()
    assert cli.main(["hook", event], stdin=io.StringIO(stdin), out=out, cwd=repo) == 0
    return out.getvalue()


def failed(repo: Path, **changes: Any) -> None:
    assert json.loads(run(repo, "post-tool-use-failure", {**FAILED, **changes})) == {}


def worked(repo: Path, command: str = "./build.sh", **changes: Any) -> None:
    payload = {**WORKED, "tool_input": {"command": command}, **changes}
    assert json.loads(run(repo, "post-tool-use", payload)) == {}


def bash_failure(command: str, error: str) -> dict[str, Any]:
    return {"tool_input": {"command": command}, "error": error}


def records(tmp_path: Path) -> list[dict[str, Any]]:
    files = list((tmp_path / "state").rglob(f"session-{FAILED['session_id']}.json"))
    if not files:
        return []
    found: list[dict[str, Any]] = json.loads(files[0].read_text()).get("failures", [])
    return found


# --- recording -------------------------------------------------------------------------------


def test_a_failure_and_what_worked_after_it_are_recorded(repo: Path, tmp_path: Path) -> None:
    failed(repo)
    worked(repo)
    [r] = records(tmp_path)
    assert r["command"] == "dotnet build"
    assert r["exit_code"] == 1
    assert r["output"][0].startswith("MSBUILD : error MSB1011")
    assert r["output_withheld"] == 0
    assert r["prompt_id"] == FAILED["prompt_id"]
    assert r["when_utc"].endswith("Z")
    assert r["after"] == ["./build.sh"]


def test_commands_from_another_turn_are_not_noted(repo: Path, tmp_path: Path) -> None:
    failed(repo)
    worked(repo, prompt_id="another-turn")
    assert records(tmp_path)[0]["after"] == []


def test_a_success_with_nothing_failed_writes_nothing(repo: Path, tmp_path: Path) -> None:
    worked(repo)
    assert not list((tmp_path / "state").rglob("session-*.json"))


@pytest.mark.parametrize(
    "changes",
    [
        {"is_interrupt": True},
        {"tool_input": {"command": "mem add --kind gotcha"}},
        # the exit code may be mem's: it ends the chain or is joined by &&, || or a pipe
        {"tool_input": {"command": "cat notes.txt; mem list"}},
        {"tool_input": {"command": "dotnet build && mem list;"}},
        {"tool_input": {"command": "mem list && dotnet build"}},
        {"tool_input": {"command": "mem list | grep x; dotnet build"}},
        {"tool_name": "Edit", "tool_input": {"file_path": "x"}},
        {"error": None},
    ],
)
def test_what_is_not_recorded(repo: Path, tmp_path: Path, changes: dict[str, Any]) -> None:
    failed(repo, **changes)
    assert records(tmp_path) == []


@pytest.mark.parametrize("command", ["mem list; dotnet build", "mem show x\ndotnet build"])
def test_a_failure_after_mem_and_a_semicolon_is_recorded(
    repo: Path, tmp_path: Path, command: str
) -> None:
    failed(repo, tool_input={"command": command})  # the exit code is dotnet's, not mem's
    [r] = records(tmp_path)
    assert r["command"] == command


def test_a_chain_with_work_besides_mem_is_noted_as_what_worked(repo: Path, tmp_path: Path) -> None:
    failed(repo)
    worked(repo, command="./build.sh && mem list")
    assert records(tmp_path)[0]["after"] == ["./build.sh && mem list"]


def test_mem_and_other_tools_are_not_noted_as_what_worked(repo: Path, tmp_path: Path) -> None:
    failed(repo)
    worked(repo, command="mem list")
    worked(repo, command="mem list && mem show x")
    worked(repo, tool_name="Edit")
    assert records(tmp_path)[0]["after"] == []


# --- secrets ---------------------------------------------------------------------------------


def test_a_command_holding_a_secret_is_not_recorded(repo: Path, tmp_path: Path) -> None:
    command = f'curl -H "Authorization: token {FAKE_GITHUB_TOKEN}" https://api.example.test'
    failed(repo, **bash_failure(command, "Exit code 22\ncurl: (22) 401"))
    assert records(tmp_path) == []


def test_output_lines_that_may_hold_a_secret_are_withheld(repo: Path, tmp_path: Path) -> None:
    error = (
        f"Exit code 1\nconnecting\nusing key {FAKE_GITHUB_TOKEN}\nthe password was refused\ndone"
    )
    failed(repo, **bash_failure("./deploy.sh", error))
    [r] = records(tmp_path)
    assert r["output"] == ["connecting", "done"]
    assert r["output_withheld"] == 2
    assert FAKE_GITHUB_TOKEN not in json.dumps(r)


def test_a_success_holding_a_secret_is_not_noted(repo: Path, tmp_path: Path) -> None:
    failed(repo)
    worked(repo, command=f"GITHUB_TOKEN={FAKE_GITHUB_TOKEN} ./build.sh")
    assert records(tmp_path)[0]["after"] == []


# --- limits (from settings) ------------------------------------------------------------------


def recorder(**limits: int) -> failures.Recorder:
    return failures.Recorder(Scanner(), Failures(**limits))


def test_only_the_last_output_lines_are_kept() -> None:
    error = "Exit code 2\n" + "\n".join(f"line {i}" for i in range(30)) + "\n\n"
    r = recorder(output_lines=3).record("make", error, "p", NOW)
    assert r is not None
    assert r["output"] == ["line 27", "line 28", "line 29"]


def test_long_commands_and_lines_are_cut() -> None:
    r = recorder(command_max_chars=10, line_max_chars=5).record(
        "x" * 50, "Exit code 1\n" + "y" * 50, "p", NOW
    )
    assert r is not None
    assert r["command"] == "x" * 9 + "…"
    assert r["output"] == ["yyyy…"]


def test_only_the_latest_failures_wait() -> None:
    rec = recorder(max_pending=2)
    kept: list[Any] = []
    for i in range(4):
        new = rec.record(f"cmd {i}", "Exit code 1", "p", NOW)
        assert new is not None
        kept = rec.added(kept, new)
    assert [r["command"] for r in kept] == ["cmd 2", "cmd 3"]


def test_commands_after_are_capped_and_not_repeated() -> None:
    rec = recorder(commands_after=2)
    new = rec.record("dotnet build", "Exit code 1", "p", NOW)
    assert new is not None
    kept = [new]
    for command in ["dotnet build X.slnx", "dotnet build X.slnx", "./build.sh", "ls"]:
        kept = rec.followed(kept, "p", command)
    assert kept[0]["after"] == ["dotnet build X.slnx", "./build.sh"]


@pytest.mark.parametrize(
    ("error", "expected"),
    [
        ("Exit code 1", (1, [])),
        ("Exit code 127\nbash: foo: command not found", (127, ["bash: foo: command not found"])),
        ("Command timed out", (None, ["Command timed out"])),
        ("", (None, [])),
    ],
)
def test_parse_error(error: str, expected: tuple[int | None, list[str]]) -> None:
    assert failures.parse_error(error) == expected


# --- PreCompact ------------------------------------------------------------------------------


def test_pre_compact_gives_plain_text_naming_the_waiting_failures(repo: Path) -> None:
    failed(repo)
    out = run(repo, "pre-compact", {"session_id": FAILED["session_id"], "trigger": "auto"})
    assert not out.startswith("{")  # instructions, not JSON
    assert "`dotnet build`" in out
    assert "waiting to be reviewed" in out


def test_pre_compact_with_nothing_waiting_prints_nothing(repo: Path) -> None:
    assert run(repo, "pre-compact", {"session_id": "s-1", "trigger": "manual"}) == ""


def test_pre_compact_outside_a_memory_repo_prints_nothing(tmp_path: Path) -> None:
    out = io.StringIO()
    stdin = io.StringIO(json.dumps({"session_id": "s", "cwd": str(tmp_path)}))
    assert cli.main(["hook", "pre-compact"], stdin=stdin, out=out, cwd=tmp_path) == 0
    assert out.getvalue() == ""


def test_a_failing_pre_compact_prints_nothing_and_logs(
    repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def broken(ctx: object) -> dict[str, Any]:
        raise RuntimeError("boom")

    monkeypatch.setitem(events.HANDLERS, "pre-compact", broken)
    assert run(repo, "pre-compact", {"session_id": "s-1"}) == ""
    [log] = list((tmp_path / "state").rglob("errors.log"))
    assert "pre-compact RuntimeError: boom" in log.read_text()


# --- the Stop sweep ----------------------------------------------------------------------------


def stop(repo: Path, active: bool = False) -> dict[str, Any]:
    payload = {"session_id": FAILED["session_id"], "stop_hook_active": active}
    answer: dict[str, Any] = json.loads(run(repo, "stop", payload))
    return answer


def test_a_failure_with_what_worked_after_it_is_swept_once(repo: Path, tmp_path: Path) -> None:
    failed(repo)
    worked(repo)
    answer = stop(repo)
    assert answer["decision"] == "block"
    reason = answer["reason"]
    assert "`dotnet build` (exit 1), ending: MSBUILD : error MSB1011" in reason
    assert "then these ran successfully: `./build.sh`" in reason
    assert 'source = "failure"' in reason
    assert "command_regex" in reason
    assert "will still be there next time" in reason  # the gotcha test: a lasting cause
    assert "passed when simply run again may still have a lasting cause" in reason
    assert stop(repo) == {}  # taken: asked about once
    assert records(tmp_path) == []


def test_a_fix_naming_a_file_with_a_secret_word_is_still_shown(repo: Path) -> None:
    # Node light-start trial, Bug 2: "tokens" in gen-tokens.js hid the fix from the sweep.
    failed(repo, tool_input={"command": "node --test"})
    worked(repo, "node scripts/gen-tokens.js && node --test")
    reason = stop(repo)["reason"]
    assert "then these ran successfully: `node scripts/gen-tokens.js && node --test`" in reason


def test_the_sweep_says_when_not_to_use_note(repo: Path) -> None:
    # Node light-start trial, Bug 3: a rule matching only a wrong command was made a note.
    failed(repo)
    worked(repo)
    reason = stop(repo)["reason"]
    assert 'add `strength = "note"`' in reason
    assert "matches only a form that is never right" in reason
    assert "leave `strength` out" in reason


def test_a_failure_nothing_fixed_is_dropped_without_asking(repo: Path, tmp_path: Path) -> None:
    failed(repo)
    assert stop(repo) == {}
    assert records(tmp_path) == []


def test_the_loop_guard_leaves_failures_for_the_next_stop(repo: Path, tmp_path: Path) -> None:
    failed(repo)
    worked(repo)
    assert stop(repo, active=True) == {}
    assert len(records(tmp_path)) == 1


def test_a_stated_rule_and_a_failure_share_one_sweep(repo: Path) -> None:
    prompt = {"session_id": FAILED["session_id"], "prompt": "Always build with the script."}
    run(repo, "user-prompt-submit", prompt)
    failed(repo)
    worked(repo)
    reason = stop(repo)["reason"]
    assert '"always"' in reason
    assert "`dotnet build`" in reason
    assert stop(repo) == {}


def test_the_sweep_shows_the_last_output_lines_from_settings(repo: Path) -> None:
    (repo / ".memory" / "settings.toml").write_text("[failures]\nsweep_output_lines = 1\n")
    failed(repo, **bash_failure("make", "Exit code 2\nfirst\nsecond\nlast"))
    worked(repo, command="make all")
    reason = stop(repo)["reason"]
    assert "ending: last\n" in reason
    assert "second" not in reason


# --- command rules ---------------------------------------------------------------------------

TOOLING = """\
[[entry]]
id = "build-with-script"
text = "Plain dotnet build fails here (two solutions at the root); run ./build.sh instead."
why = "The root holds DemoApp.slnx and Seed.slnx, so dotnet build can't pick one (MSB1011)."
said_by = "Ann"
recorded_by = "Ann"
when_utc = 2026-12-04T18:00:00Z
source = "failure"
trigger = { command_regex = '^dotnet build\\s*$' }
"""


def bash(repo: Path, command: str, session_id: str = "s-1") -> dict[str, Any]:
    payload = {
        "session_id": session_id,
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "tool_input": {"command": command},
    }
    answer: dict[str, Any] = json.loads(run(repo, "pre-tool-use", payload))
    return answer


@pytest.mark.parametrize(
    "command", ["dotnet build", "cd src && dotnet build", "ls; dotnet build  "]
)
def test_a_command_rule_comes_up_before_the_command(repo: Path, command: str) -> None:
    (repo / ".memory" / "tooling.toml").write_text(TOOLING)
    output = bash(repo, command)["hookSpecificOutput"]
    assert output["hookEventName"] == "PreToolUse"
    assert "agreed rules for this command" in output["additionalContext"]
    assert "[build-with-script]" in output["additionalContext"]


def test_a_command_rule_comes_up_once_per_session(repo: Path) -> None:
    (repo / ".memory" / "tooling.toml").write_text(TOOLING)
    assert bash(repo, "dotnet build")
    assert bash(repo, "dotnet build") == {}
    assert bash(repo, "dotnet build", session_id="s-2")


@pytest.mark.parametrize("command", ["dotnet build DemoApp.slnx", "./build.sh", "mem show x"])
def test_other_commands_bring_up_nothing(repo: Path, command: str) -> None:
    (repo / ".memory" / "tooling.toml").write_text(TOOLING)
    assert bash(repo, command) == {}


def test_a_command_rule_is_in_the_session_start_index(repo: Path) -> None:
    (repo / ".memory" / "tooling.toml").write_text(TOOLING)
    payload = {"session_id": "s-1", "hook_event_name": "SessionStart", "source": "startup"}
    context = json.loads(run(repo, "session-start", payload))["hookSpecificOutput"]
    assert "- [build-with-script] tooling: " in context["additionalContext"]
    assert "(for commands matching `^dotnet build\\s*$`)" in context["additionalContext"]
