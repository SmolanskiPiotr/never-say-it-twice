"""The hooks' side of the suspicions ledger: sightings, clean runs, session decay, raising."""

from __future__ import annotations

import io
import json
import subprocess
from pathlib import Path
from typing import Any

import pytest

from nsit import cli

SESSION = "ledger-test"
PROMPT = "p1"
RACE = (
    'id = "post-build-race"\ntext = "Post-build steps race."\ncommand_regex = \'^\\./build\\.sh\'\n'
)
QUIRK = 'id = "godot-ready-order"\ntext = "Parent logic sometimes missing."\n'


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "repo"
    subprocess.run(["git", "init", "-q", str(path)], check=True)
    subprocess.run(["git", "config", "user.name", "Ann"], cwd=path, check=True)
    (path / ".memory").mkdir()
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    return path


def hook(repo: Path, event: str, payload: dict[str, Any]) -> dict[str, Any]:
    stdin = json.dumps({"session_id": SESSION, "prompt_id": PROMPT, "cwd": str(repo), **payload})
    out = io.StringIO()
    assert cli.main(["hook", event], stdin=io.StringIO(stdin), out=out, cwd=repo) == 0
    answer: dict[str, Any] = json.loads(out.getvalue() or "{}")
    return answer


def mem(repo: Path, *argv: str, stdin: str = "") -> tuple[int, str]:
    out, err = io.StringIO(), io.StringIO()
    code = cli.main(list(argv), stdin=io.StringIO(stdin), out=out, err=err, cwd=repo)
    return code, out.getvalue() + err.getvalue()


def failed(repo: Path, command: str = "./build.sh") -> None:
    payload = {"tool_name": "Bash", "tool_input": {"command": command}, "error": "Exit code 1\nx"}
    hook(repo, "post-tool-use-failure", payload)


def passed(repo: Path, command: str = "./build.sh") -> None:
    hook(repo, "post-tool-use", {"tool_name": "Bash", "tool_input": {"command": command}})


def edited(repo: Path) -> None:
    hook(repo, "post-tool-use", {"tool_name": "Edit", "tool_input": {"file_path": "a.cs"}})


def stop(repo: Path) -> str:
    return str(hook(repo, "stop", {"stop_hook_active": False}).get("reason", ""))


def score(repo: Path, entry_id: str) -> int | None:
    listing = mem(repo, "suspicions")[1]
    for line in listing.splitlines():
        if line.startswith(f"- [{entry_id}] score "):
            return int(line.split("score ")[1].split(":")[0])
    return None


def test_an_identical_rerun_that_passes_asks_about_the_ledger(repo: Path) -> None:
    failed(repo)
    passed(repo)
    reason = stop(repo)
    assert "passed when run again unchanged, with nothing else run or edited in between" in reason
    assert "`mem suspect`, without asking the person" in reason
    assert "mem suspect <<'EOF'\nid = " in reason  # the format, so no guessing


def test_an_edit_in_between_is_a_fix_not_a_flake(repo: Path) -> None:
    failed(repo)
    edited(repo)
    passed(repo)
    reason = stop(repo)
    assert "passed when run again unchanged" not in reason
    assert "mem suspect" not in reason


@pytest.mark.parametrize(
    "between",
    [
        "npm run gen",  # wrote only ignored files, which no fingerprint of the code shows
        "cp site.env.example site.env",
        "export API_TOKEN=" + "abc123def456ghi",  # may hold a secret: not shown, but it ran
    ],
)
def test_a_command_in_between_may_be_the_fix(repo: Path, between: str) -> None:
    # Node light-start trial, Bug 1: the generator, then the identical rerun.
    failed(repo, "npm test")
    passed(repo, between)
    passed(repo, "npm test")
    reason = stop(repo)
    assert "passed when run again unchanged" not in reason
    assert "mem suspect" not in reason


def test_a_failure_matching_a_suspicion_shows_the_ledger(repo: Path) -> None:
    mem(repo, "suspect", stdin=RACE)
    failed(repo, "./build.sh --release")
    passed(repo, "make")
    reason = stop(repo)
    assert "- [post-build-race] Post-build steps race. (score 5 of 10)" in reason


def test_clean_runs_count_down_but_not_pipes_or_the_rerun(repo: Path) -> None:
    mem(repo, "suspect", stdin=RACE)
    passed(repo)
    assert score(repo, "post-build-race") == 4
    passed(repo, "./build.sh 2>&1 | tail -n 40")
    assert score(repo, "post-build-race") == 4
    failed(repo)
    passed(repo)  # the identical rerun of this turn's failure: a sighting, judged at Stop
    assert score(repo, "post-build-race") == 4


def test_a_new_session_counts_down_only_suspicions_without_a_regex(repo: Path) -> None:
    mem(repo, "suspect", stdin=RACE)
    mem(repo, "suspect", stdin=QUIRK)
    hook(repo, "session-start", {"source": "startup"})
    assert score(repo, "godot-ready-order") == 4
    assert score(repo, "post-build-race") == 5
    hook(repo, "session-start", {"source": "resume"})
    assert score(repo, "godot-ready-order") == 4


def test_a_damaged_ledger_is_told_to_the_person_and_left_alone(repo: Path, tmp_path: Path) -> None:
    mem(repo, "suspect", stdin=RACE)
    [ledger] = list((tmp_path / "state").rglob("suspicions.json"))
    ledger.write_text("nonsense")
    answer = hook(repo, "session-start", {"source": "startup"})
    assert "suspicions ledger" in answer["systemMessage"]
    assert "can't be read" in answer["systemMessage"]
    passed(repo)
    assert ledger.read_text() == "nonsense"


def test_a_suspicion_over_its_threshold_is_raised_once_per_session(repo: Path) -> None:
    mem(repo, "suspect", stdin=RACE)
    mem(repo, "suspect", stdin=RACE)  # score 10: at raise_at
    reason = stop(repo)  # no failure this turn: raised all the same
    assert "[post-build-race] keeps coming back" in reason
    assert "Seen 2 times in 2 runs" in reason
    assert "mem suspect --dismiss post-build-race" in reason
    assert "If you find nothing to keep, tell them what you found" in reason
    assert "Don't investigate before they answer" in reason
    assert stop(repo) == ""  # once per session


def test_questions_off_keeps_the_ledger_quiet(repo: Path) -> None:
    (repo / ".memory" / "settings.toml").write_text('[suspicions]\nquestions = "off"\n')
    mem(repo, "suspect", stdin=RACE)
    mem(repo, "suspect", stdin=RACE)
    assert stop(repo) == ""
    assert score(repo, "post-build-race") == 10


def test_a_compound_command_matches_a_suspicion(repo: Path) -> None:
    mem(repo, "suspect", stdin=RACE)
    failed(repo, 'ls -la && ./build.sh; echo "EXIT: $?"')
    passed(repo, "make")
    assert "- [post-build-race]" in stop(repo)


def test_a_sighting_that_reaches_the_threshold_is_raised_at_once(repo: Path) -> None:
    mem(repo, "suspect", stdin=RACE)
    failed(repo)
    passed(repo, "make")
    assert "keeps coming back" not in stop(repo)  # score 5: the sweep shows the ledger
    mem(repo, "suspect", stdin=RACE)  # Claude records the sighting: score 10
    raised = hook(repo, "stop", {"stop_hook_active": True})
    assert raised["decision"] == "block"
    assert "[post-build-race] keeps coming back" in raised["reason"]
    assert hook(repo, "stop", {"stop_hook_active": True}) == {}  # once per session
