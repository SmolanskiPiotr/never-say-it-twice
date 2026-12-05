"""The suspicions ledger: scoring without dates, the cap, and `mem suspect` / `mem suspicions`."""

from __future__ import annotations

import io
import json
import subprocess
from pathlib import Path

import pytest

from nsit import cli
from nsit.core import suspicions
from nsit.core.settings import Suspicions as Limits
from nsit.core.suspicions import Report, Suspicion

LIMITS = Limits()  # k = 5, raised at 10, 20 kept
NOW = "2026-12-05T12:00:00Z"
RACE = Report("post-build-race", "Post-build steps A and B race.", r"^\./build\.sh")
FAKE_GITHUB_TOKEN = "ghp_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r8"  # split so no scanner flags it


def run_pattern(pattern: str, report: Report = RACE) -> list[Suspicion]:
    """Play a run pattern: F = failed and judged this suspicion, . = a clean matching run."""
    ledger: list[Suspicion] = []
    for step in pattern:
        if step == "F":
            ledger, _ = suspicions.seen(ledger, report, NOW, LIMITS)
        else:
            ledger = suspicions.clean_run(ledger, "./build.sh")
    return ledger


# --- scoring ---------------------------------------------------------------------------------


def test_a_one_in_four_race_climbs_to_the_question() -> None:
    # Raising is checked right after a sighting, so each pattern ends on one.
    assert suspicions.due(run_pattern("F..." * 2 + "F"), LIMITS) is None  # 3 sightings: not yet
    ledger = run_pattern("F..." * 3 + "F")
    [s] = ledger
    assert s.score >= LIMITS.raise_at
    assert (s.flakes, s.runs) == (4, 13)
    assert suspicions.due(ledger, LIMITS) == s


def test_a_one_in_ten_blip_fades_away() -> None:
    assert run_pattern("F" + "." * 9 + "F" + "." * 9) == []


def test_no_runs_no_change() -> None:
    ledger = run_pattern("F")
    assert suspicions.clean_run(ledger, "git status") == ledger  # doesn't match the regex


def test_a_pipeline_never_counts_as_clean() -> None:
    ledger = run_pattern("F")
    assert suspicions.clean_run(ledger, "./build.sh 2>&1 | tail -n 40") == ledger
    assert suspicions.clean_run(ledger, "./build.sh || true")[0].score == LIMITS.flake_weight - 1


def test_one_without_a_regex_fades_by_sessions() -> None:
    ledger = run_pattern("F", Report("godot-ready-order", "Parent logic sometimes missing."))
    for _ in range(LIMITS.flake_weight - 1):
        ledger = suspicions.session_started(ledger)
    assert ledger[0].score == 1
    assert suspicions.session_started(ledger) == []
    assert suspicions.session_started(run_pattern("F")) == run_pattern("F")  # has a regex


def test_the_cap_drops_the_lowest_score() -> None:
    limits = Limits(kept=2)
    ledger, _ = suspicions.seen([], Report("a", "A."), NOW, limits)
    ledger, _ = suspicions.seen(ledger, Report("a", "A."), NOW, limits)  # score 10
    ledger, _ = suspicions.seen(ledger, Report("b", "B."), NOW, limits)  # score 5
    ledger, _ = suspicions.seen(ledger, Report("c", "C."), NOW, limits)
    assert [s.id for s in ledger] == ["a", "c"]


def test_dismissed_goes_back_to_k_and_must_climb_twice_as_high() -> None:
    ledger = run_pattern("FF")
    assert suspicions.due(ledger, LIMITS) is not None
    ledger = suspicions.dismissed(ledger, RACE.id, LIMITS)
    assert ledger[0].score == LIMITS.flake_weight
    ledger, _ = suspicions.seen(ledger, RACE, NOW, LIMITS)
    ledger, _ = suspicions.seen(ledger, RACE, NOW, LIMITS)
    assert ledger[0].score == 15  # past raise_at, not past twice it
    assert suspicions.due(ledger, LIMITS) is None
    ledger, _ = suspicions.seen(ledger, RACE, NOW, LIMITS)
    assert suspicions.due(ledger, LIMITS) is not None


@pytest.mark.parametrize(
    "data",
    [
        {"not": "a list"},
        [{"id": "x"}],  # fields missing
        [{**run_pattern("F")[0].to_json(), "score": "high"}],
        [{**run_pattern("F")[0].to_json(), "command_regex": "("}],
        [{**run_pattern("F")[0].to_json(), "surprise": 1}],
    ],
)
def test_a_damaged_ledger_is_refused_whole(data: object) -> None:
    with pytest.raises(suspicions.Unreadable):
        suspicions.from_json(data)


# --- the commands ----------------------------------------------------------------------------


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "repo"
    subprocess.run(["git", "init", "-q", str(path)], check=True)
    (path / ".memory").mkdir()
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    return path


def mem(repo: Path, *argv: str, stdin: str = "") -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    code = cli.main(list(argv), stdin=io.StringIO(stdin), out=out, err=err, cwd=repo)
    return code, out.getvalue(), err.getvalue()


RACE_TOML = (
    'id = "post-build-race"\ntext = "Post-build steps A and B race."\n'
    "command_regex = '^\\./build\\.sh'\n"
)


def ledger_path(tmp_path: Path) -> Path:
    [found] = list((tmp_path / "state").rglob("suspicions.json"))
    return found


def test_suspect_notes_then_adds_and_the_list_shows_it(repo: Path) -> None:
    code, out, _ = mem(repo, "suspect", stdin=RACE_TOML)
    assert code == 0
    assert "post-build-race noted (new; score 5 of 10" in out
    assert "don't mention it" in out
    out = mem(repo, "suspect", stdin=RACE_TOML)[1]
    assert "seen 2 times in 2 runs; score 10 of 10" in out
    listing = mem(repo, "suspicions")[1]
    assert "[post-build-race] score 10: Post-build steps A and B race." in listing
    assert "1 suspicion(s) being watched" in mem(repo, "status")[1]


def test_dismiss_and_drop(repo: Path) -> None:
    mem(repo, "suspect", stdin=RACE_TOML)
    assert "dismissed" in mem(repo, "suspect", "--dismiss", "post-build-race")[1]
    assert "dismissed once" in mem(repo, "suspicions")[1]
    assert "removed" in mem(repo, "suspect", "--drop", "post-build-race")[1]
    assert "no suspicions" in mem(repo, "suspicions")[1]
    code, _, err = mem(repo, "suspect", "--drop", "post-build-race")
    assert code != 0
    assert "no suspicion post-build-race" in err


@pytest.mark.parametrize(
    ("stdin", "said"),
    [
        ('id = "Bad Id"\ntext = "x"\n', "id: lowercase words"),
        ('id = "a"\ntext = ""\n', "text: one sentence"),
        ('id = "a"\ntext = "x"\ncommand_regex = "("\n', "not a valid regex"),
        ('id = "a"\ntext = "x"\nwhy = "y"\n', "nothing else"),
    ],
)
def test_bad_input_is_refused(repo: Path, stdin: str, said: str) -> None:
    code, _, err = mem(repo, "suspect", stdin=stdin)
    assert code != 0
    assert said in err


def test_a_secret_is_refused_and_never_repeated(repo: Path, tmp_path: Path) -> None:
    stdin = f'id = "auth-flake"\ntext = "Fails with token {FAKE_GITHUB_TOKEN}."\n'
    code, out, err = mem(repo, "suspect", stdin=stdin)
    assert code != 0
    assert "may hold a secret" in err
    assert FAKE_GITHUB_TOKEN not in out + err
    assert not list((tmp_path / "state").rglob("suspicions.json"))


def test_a_damaged_ledger_is_reported_and_left_alone(repo: Path, tmp_path: Path) -> None:
    mem(repo, "suspect", stdin=RACE_TOML)
    path = ledger_path(tmp_path)
    path.write_text("[{broken")
    code, _, err = mem(repo, "suspect", stdin=RACE_TOML)
    assert code != 0
    assert "can't be read" in err
    assert "delete it to start over" in err
    assert path.read_text() == "[{broken"  # never rewritten
    assert "can't be read" in mem(repo, "status")[1]
    assert mem(repo, "suspicions")[0] != 0


def test_the_ledger_file_is_plain_json(repo: Path, tmp_path: Path) -> None:
    mem(repo, "suspect", stdin=RACE_TOML)
    [item] = json.loads(ledger_path(tmp_path).read_text())
    assert item["id"] == "post-build-race"
    assert item["command_regex"] == "^\\./build\\.sh"
