from __future__ import annotations

import stat
import subprocess
from pathlib import Path

import pytest

from nsit.io import git, session, state

TIMEOUT = 5


def sh(*args: str, cwd: Path) -> None:
    subprocess.run(args, cwd=cwd, check=True, capture_output=True)


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    path = tmp_path / "repo"
    path.mkdir()
    sh("git", "init", "-q", "-b", "main", cwd=path)
    sh("git", "config", "user.name", "Sam Fixture", cwd=path)
    sh("git", "config", "user.email", "sam@fixture.invalid", cwd=path)
    (path / "a.txt").write_text("a\n", encoding="utf-8")
    sh("git", "add", "a.txt", cwd=path)
    sh("git", "-c", "commit.gpgsign=false", "commit", "-q", "-m", "first", cwd=path)
    return path


def test_user_name_is_the_name_never_the_email(repo: Path) -> None:
    assert git.user_name(repo, TIMEOUT) == "Sam Fixture"


def test_toplevel_from_a_subfolder(repo: Path) -> None:
    sub = repo / "src"
    sub.mkdir()
    assert git.toplevel(sub, TIMEOUT) == repo.resolve()


def test_outside_a_repo_gives_none(tmp_path: Path) -> None:
    outside = tmp_path / "plain"
    outside.mkdir()
    assert git.toplevel(outside, TIMEOUT) is None
    assert git.common_dir(outside, TIMEOUT) is None


def test_missing_git_gives_none(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PATH", "")
    assert git.user_name(repo, TIMEOUT) is None


def test_worktrees_share_one_common_dir_and_state(repo: Path, tmp_path: Path) -> None:
    other = tmp_path / "other-worktree"
    sh("git", "worktree", "add", "-q", "-b", "side", str(other), cwd=repo)
    main_dir = git.common_dir(repo, TIMEOUT)
    side_dir = git.common_dir(other, TIMEOUT)
    assert main_dir is not None
    assert main_dir == side_dir
    assert state.repo_id(main_dir) == state.repo_id(side_dir)


def test_state_folder_is_under_xdg_and_private(repo: Path, tmp_path: Path) -> None:
    common = git.common_dir(repo, TIMEOUT)
    assert common is not None
    env = {"XDG_STATE_HOME": str(tmp_path / "xdg"), "HOME": str(tmp_path / "home")}
    folder = state.repo_state_dir(common, env)
    assert folder == tmp_path / "xdg" / "never-say-it-twice" / state.repo_id(common)
    assert stat.S_IMODE(folder.stat().st_mode) == state.STATE_DIR_MODE
    assert not str(folder).startswith(str(repo))  # never inside the repo


@pytest.mark.parametrize("xdg", ["", "relative/path"])
def test_state_home_falls_back_to_local_state(xdg: str, tmp_path: Path) -> None:
    env = {"XDG_STATE_HOME": xdg, "HOME": str(tmp_path)}
    assert state.state_home(env) == tmp_path / ".local" / "state"


def test_repo_ids_differ_between_repos(tmp_path: Path) -> None:
    assert state.repo_id(tmp_path / "a") != state.repo_id(tmp_path / "b")
    assert len(state.repo_id(tmp_path)) == state.REPO_ID_CHARS


def test_a_session_adds_puts_and_takes(tmp_path: Path) -> None:
    s = session.Session(tmp_path, "s/1", TIMEOUT)
    assert s.add("shown", ["a", "b", "a"]) == ["a", "b"]
    assert s.add("shown", ["b", "c"]) == ["c"]  # only the new ones come back
    s.put("capture", ["never"])
    assert s.take("capture") == ["never"]
    assert s.take("capture") is None
    assert s.load() == {"shown": ["a", "b", "c"]}
    assert s.path.name == "session-s_1.json"  # unsafe characters never reach the file name
