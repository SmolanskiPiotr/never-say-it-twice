from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MAKE_FIXTURE = ROOT / "scripts" / "make-fixture"


def git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True, text=True, check=True
    ).stdout.strip()


@pytest.fixture(scope="module")
def fixture_repo(tmp_path_factory: pytest.TempPathFactory) -> Path:
    dest = tmp_path_factory.mktemp("fixture") / "bookshelf"
    out = subprocess.run([str(MAKE_FIXTURE), str(dest)], capture_output=True, text=True, check=True)
    assert out.stdout.strip() == str(dest)
    return dest


def test_history_is_fixed(fixture_repo: Path) -> None:
    assert git(fixture_repo, "branch", "--show-current") == "main"
    assert git(fixture_repo, "log", "--format=%s", "main").splitlines() == [
        "Add an ISBN column",
        "Create the Bookshelf API",
    ]
    assert git(fixture_repo, "log", "--format=%s", "-1", "redesign") == (
        "Redesign the catalogue page (WIP)"
    )
    assert git(fixture_repo, "status", "--porcelain") == ""


def test_redesign_is_not_merged(fixture_repo: Path) -> None:
    merged = git(fixture_repo, "branch", "--merged", "main", "--format=%(refname:short)")
    assert "redesign" not in merged.split()


def test_existing_folder_is_refused(tmp_path: Path) -> None:
    out = subprocess.run(
        [str(MAKE_FIXTURE), str(tmp_path)], capture_output=True, text=True, check=False
    )
    assert out.returncode == 2
    assert "already exists" in out.stderr


@pytest.mark.skipif(shutil.which("dotnet") is None, reason="needs the .NET SDK")
def test_builds_and_checks_pass(fixture_repo: Path) -> None:
    subprocess.run([str(fixture_repo / "build.sh")], capture_output=True, check=True)
    checks = subprocess.run(
        [str(fixture_repo / "run-tests.sh")], capture_output=True, text=True, check=True
    )
    assert "All checks passed." in checks.stdout


@pytest.mark.skipif(shutil.which("dotnet") is None, reason="needs the .NET SDK")
def test_plain_dotnet_build_hits_the_quirk(fixture_repo: Path) -> None:
    out = subprocess.run(
        ["dotnet", "build"], cwd=fixture_repo, capture_output=True, text=True, check=False
    )
    assert out.returncode != 0
    assert "MSB1011" in out.stdout + out.stderr
