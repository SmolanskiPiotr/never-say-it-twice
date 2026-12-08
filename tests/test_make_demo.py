from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MAKE_DEMO = ROOT / "scripts" / "make-demo"


def git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True, text=True, check=True
    ).stdout.strip()


@pytest.fixture(scope="module")
def demo_repo(tmp_path_factory: pytest.TempPathFactory) -> Path:
    base = tmp_path_factory.mktemp("demo")
    env = {**os.environ, "XDG_STATE_HOME": str(base / "state")}
    dest = base / "unitly"
    out = subprocess.run(
        [str(MAKE_DEMO), str(dest)], capture_output=True, text=True, check=True, env=env
    )
    assert out.stdout.strip() == str(dest)
    return dest


def test_history_and_remote(demo_repo: Path) -> None:
    assert git(demo_repo, "branch", "--show-current") == "main"
    assert git(demo_repo, "log", "--format=%s", "main").splitlines() == [
        "Set up project memory",
        "Add temperatures",
        "Create Unitly",
    ]
    assert git(demo_repo, "log", "--format=%s", "-1", "json-output") == (
        "JSON output for the label printer (WIP)"
    )
    assert "json-output" not in git(demo_repo, "branch", "--merged", "main").split()
    assert git(demo_repo, "status", "--porcelain") == ""
    assert git(demo_repo, "rev-parse", "origin/main") == git(demo_repo, "rev-parse", "main")


def test_rules_are_seeded_and_the_repo_has_no_name_of_its_own(demo_repo: Path) -> None:
    memory = demo_repo / ".memory"
    assert 'id = "push-only-from-ci"' in (memory / "tooling.toml").read_text()
    assert 'branch_merged = "json-output"' in (memory / "constraints.toml").read_text()
    local = subprocess.run(
        ["git", "-C", str(demo_repo), "config", "--local", "user.name"],
        capture_output=True,
        check=False,
    )
    assert local.returncode != 0


def test_existing_folder_is_refused(tmp_path: Path) -> None:
    out = subprocess.run(
        [str(MAKE_DEMO), str(tmp_path)], capture_output=True, text=True, check=False
    )
    assert out.returncode == 2
    assert "already exists" in out.stderr


@pytest.mark.skipif(shutil.which("dotnet") is None, reason="needs the .NET SDK")
def test_builds_and_checks_pass_but_plain_build_fails(demo_repo: Path) -> None:
    subprocess.run([str(demo_repo / "build.sh")], capture_output=True, check=True)
    checks = subprocess.run(
        [str(demo_repo / "run-tests.sh")], capture_output=True, text=True, check=True
    )
    assert "All checks passed." in checks.stdout
    plain = subprocess.run(
        ["dotnet", "build"], cwd=demo_repo, capture_output=True, text=True, check=False
    )
    assert plain.returncode != 0
    assert "MSB1011" in plain.stdout + plain.stderr
