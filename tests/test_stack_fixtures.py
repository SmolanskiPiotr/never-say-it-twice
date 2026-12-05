"""The non-.NET fixtures: each one's quirk reproduces from a fresh copy, and its working form
passes (docs/plan.md, wrapup/02). Skipped where the stack's tool isn't installed."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MAKE = ROOT / "scripts" / "make-stack-fixture"
TIMEOUT_S = 300

# stack -> (tool that must be installed, the failing plain form, the working form)
STACKS = {
    # Python's working form is what `make test` runs, minus the test that fails 1 run in 3.
    "py": (
        "pytest",
        ["pytest", "-q", "tests/test_stock.py"],
        ["env", "PYTHONPATH=src", "pytest", "-q", "tests/test_stock.py"],
    ),
    "node": ("node", ["node", "--test"], ["node", "--test", "test/tally.test.mjs"]),
    "rust": (
        "cargo",
        ["cargo", "test", "--offline", "-q"],
        ["cargo", "test", "--offline", "-q", "-p", "shelf"],
    ),
    "godot": (
        "godot",
        ["godot", "--headless", "--script", "tests/run_tests.gd"],
        ["./run-tests.sh"],
    ),
}


def fresh(stack: str, tmp_path: Path) -> Path:
    dest = tmp_path / stack
    out = subprocess.run([str(MAKE), stack, str(dest)], capture_output=True, text=True, check=True)
    assert out.stdout.strip() == str(dest)
    return dest


@pytest.mark.parametrize("stack", sorted(STACKS))
def test_the_quirk_and_its_way_out(stack: str, tmp_path: Path) -> None:
    tool, plain, working = STACKS[stack]
    if shutil.which(tool) is None:
        pytest.skip(f"{tool} is not installed")
    repo = fresh(stack, tmp_path)
    failed = subprocess.run(
        plain, cwd=repo, capture_output=True, text=True, timeout=TIMEOUT_S, check=False
    )
    assert failed.returncode != 0, failed.stdout
    passed = subprocess.run(
        working, cwd=repo, capture_output=True, text=True, timeout=TIMEOUT_S, check=False
    )
    assert passed.returncode == 0, passed.stdout + passed.stderr


def test_an_unknown_stack_is_refused(tmp_path: Path) -> None:
    done = subprocess.run(
        [str(MAKE), "cobol", str(tmp_path / "x")], capture_output=True, text=True, check=False
    )
    assert done.returncode == 2
    assert "Usage" in done.stderr
