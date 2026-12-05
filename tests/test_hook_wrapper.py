"""Hook-contract tests for the wrapper every hook runs through (`mem hook <event>`)."""

from __future__ import annotations

import io
import json
import string
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

from nsit import cli
from nsit.core.settings import Settings
from nsit.hooks import events
from nsit.hooks.runner import PLAIN_TEXT_EVENTS, HookContext
from nsit.io import git

ROOT = Path(__file__).resolve().parents[1]
MEM = ROOT / "solution" / "bin" / "mem"
HOOKS_JSON = ROOT / "solution" / "hooks" / "hooks.json"

PRE_TOOL_USE = {
    "session_id": "s-1",
    "hook_event_name": "PreToolUse",
    "tool_name": "Bash",
    "tool_input": {"command": "dotnet build"},
}


@dataclass
class Run:
    code: int
    out: str
    err: str

    @property
    def answer(self) -> dict[str, Any]:
        lines = self.out.splitlines()
        assert len(lines) == 1, f"not exactly one line of output: {self.out!r}"
        parsed: dict[str, Any] = json.loads(lines[0])
        return parsed


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "repo"
    subprocess.run(["git", "init", "-q", str(path)], check=True)
    (path / ".memory").mkdir()
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    monkeypatch.delenv("CLAUDE_PROJECT_DIR", raising=False)
    return path


def hook(cwd: Path, event: str, payload: dict[str, Any] | str = PRE_TOOL_USE) -> Run:
    stdin = payload if isinstance(payload, str) else json.dumps({**payload, "cwd": str(cwd)})
    out, err = io.StringIO(), io.StringIO()
    code = cli.main(["hook", event], stdin=io.StringIO(stdin), out=out, err=err, cwd=cwd)
    return Run(code, out.getvalue(), err.getvalue())


def error_log(tmp_path: Path) -> str:
    logs = list((tmp_path / "state").rglob("errors.log"))
    return logs[0].read_text(encoding="utf-8") if logs else ""


def handler(monkeypatch: pytest.MonkeyPatch, event: str, fn: Any) -> None:
    monkeypatch.setitem(events.HANDLERS, event, fn)


# --- the normal path ---------------------------------------------------------------------------


@pytest.mark.parametrize("event", sorted(set(events.EVENTS) - PLAIN_TEXT_EVENTS))
def test_every_event_answers_one_json_object(repo: Path, event: str) -> None:
    run = hook(repo, event)
    assert run.code == cli.EXIT_OK
    assert run.answer == {}
    assert run.err == ""


@pytest.mark.parametrize("event", sorted(PLAIN_TEXT_EVENTS))
def test_plain_text_events_print_nothing_when_there_is_nothing_to_say(
    repo: Path, event: str
) -> None:
    run = hook(repo, event)
    assert (run.code, run.out, run.err) == (cli.EXIT_OK, "", "")


def test_without_memory_the_answer_is_empty(tmp_path: Path) -> None:
    plain = tmp_path / "plain"
    subprocess.run(["git", "init", "-q", str(plain)], check=True)
    assert hook(plain, "pre-tool-use").answer == {}


def test_outside_a_repo_the_answer_is_empty(tmp_path: Path) -> None:
    assert hook(tmp_path, "session-start").answer == {}


def test_the_handler_gets_the_context(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[HookContext] = []

    def record(ctx: HookContext) -> dict[str, Any]:
        seen.append(ctx)
        return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": "x"}}

    handler(monkeypatch, "pre-tool-use", record)
    run = hook(repo, "pre-tool-use")
    assert run.answer["hookSpecificOutput"]["additionalContext"] == "x"
    (ctx,) = seen
    assert ctx.root == repo.resolve()
    assert ctx.session_id == "s-1"
    assert ctx.payload["tool_input"] == {"command": "dotnet build"}
    assert ctx.state_dir is not None
    assert ctx.state_dir.is_dir()


def test_stray_prints_never_corrupt_the_answer(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def noisy(ctx: HookContext) -> dict[str, Any]:
        print("debug output that must not reach Claude Code")
        return {"continue": True}

    handler(monkeypatch, "stop", noisy)
    assert hook(repo, "stop").out == '{"continue": true}\n'


# --- fail open, loudly ---------------------------------------------------------------------------


def boom(ctx: HookContext) -> dict[str, Any]:
    raise RuntimeError("something broke")


def test_an_exception_exits_0_with_a_message(
    repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    handler(monkeypatch, "pre-tool-use", boom)
    run = hook(repo, "pre-tool-use")
    assert run.code == cli.EXIT_OK
    message = run.answer["systemMessage"]
    assert message.startswith("never-say-it-twice: the pre-tool-use hook failed (RuntimeError)")
    assert "not blocked" in message
    assert "pre-tool-use RuntimeError: something broke" in error_log(tmp_path)


def test_each_kind_of_failure_is_shown_once_per_session(
    repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    handler(monkeypatch, "pre-tool-use", boom)
    assert "systemMessage" in hook(repo, "pre-tool-use").answer
    assert hook(repo, "pre-tool-use").answer == {}  # same session, same failure: quiet
    assert (
        "systemMessage" in hook(repo, "pre-tool-use", {**PRE_TOOL_USE, "session_id": "s-2"}).answer
    )
    assert error_log(tmp_path).count("RuntimeError") == 3  # but every one is logged


def test_the_deadline_fires(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (repo / ".memory" / "settings.toml").write_text(
        "[deadlines]\npre_tool_use_ms = 100\n", encoding="utf-8"
    )

    def slow(ctx: HookContext) -> dict[str, Any]:
        time.sleep(5)
        return {}

    handler(monkeypatch, "pre-tool-use", slow)
    started = time.monotonic()
    run = hook(repo, "pre-tool-use")
    assert time.monotonic() - started < 2
    assert run.code == cli.EXIT_OK
    assert "(deadline)" in run.answer["systemMessage"]


def test_the_deadline_covers_finding_the_repo(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A slow git must not keep the hook past its deadline: Claude Code would kill it silently."""

    def slow_git(cwd: Path, timeout_s: float) -> Path | None:
        time.sleep(5)
        return repo

    monkeypatch.setattr(git, "toplevel", slow_git)
    started = time.monotonic()
    run = hook(repo, "pre-tool-use")
    assert time.monotonic() - started < 2
    assert run.code == cli.EXIT_OK
    assert "(deadline)" in run.answer["systemMessage"]


def test_bad_input_still_exits_0_with_a_message(repo: Path) -> None:
    run = hook(repo, "pre-tool-use", "this is not json")
    assert run.code == cli.EXIT_OK
    assert "(JSONDecodeError)" in run.answer["systemMessage"]


def test_a_secret_in_an_error_is_never_logged(
    repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    secret = "gh" + "p_" + "".join(string.ascii_letters[i % 52] for i in range(36))

    def leaky(ctx: HookContext) -> dict[str, Any]:
        raise ValueError(f"bad token {secret}")

    handler(monkeypatch, "pre-tool-use", leaky)
    hook(repo, "pre-tool-use")
    log = error_log(tmp_path)
    assert secret not in log
    assert "withheld" in log


# --- as Claude Code runs it ----------------------------------------------------------------------


def test_bin_mem_hook_is_fast_and_clean(repo: Path, tmp_path: Path) -> None:
    payload = json.dumps({**PRE_TOOL_USE, "cwd": str(repo)})
    env = {"PATH": "/usr/bin:/bin", "HOME": str(tmp_path), "XDG_STATE_HOME": str(tmp_path / "s")}
    started = time.monotonic()
    result = subprocess.run(
        [sys.executable, str(MEM), "hook", "pre-tool-use"],
        input=payload,
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    elapsed = time.monotonic() - started
    assert result.returncode == 0, result.stderr
    assert result.stdout == "{}\n"
    assert result.stderr == ""
    assert elapsed < 1.0, f"a hook with nothing to do took {elapsed:.2f} s"


def test_hooks_json_covers_every_event_with_room_for_the_deadline() -> None:
    config = json.loads(HOOKS_JSON.read_text(encoding="utf-8"))["hooks"]
    deadlines = Settings().deadlines
    for name, claude_event in events.EVENTS.items():
        ((group,),) = [config[claude_event]]
        ((handler_config,),) = [group["hooks"]]
        assert handler_config["args"] == ["${CLAUDE_PLUGIN_ROOT}/bin/mem", "hook", name]
        deadline_s = getattr(deadlines, name.replace("-", "_") + "_ms") / 1000
        assert handler_config["timeout"] > deadline_s, name
