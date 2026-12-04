from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from nsit import cli

MEM = Path(__file__).resolve().parents[1] / "solution" / "bin" / "mem"


def test_version_comes_from_the_manifest() -> None:
    manifest = json.loads(cli.MANIFEST.read_text(encoding="utf-8"))
    assert cli.plugin_version() == manifest["version"]


def test_missing_version_is_an_error(tmp_path: Path) -> None:
    manifest = tmp_path / "plugin.json"
    manifest.write_text('{"name": "x"}', encoding="utf-8")
    with pytest.raises(TypeError, match="no version"):
        cli.plugin_version(manifest)


def test_no_arguments_means_status(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    # Outside a git repo, status is refused with a reason rather than a usage message.
    assert cli.main([], cwd=tmp_path) == cli.EXIT_REFUSED
    assert "not inside a git repository" in capsys.readouterr().err


def test_bin_mem_runs_as_a_script() -> None:
    result = subprocess.run(
        [sys.executable, str(MEM), "--version"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == cli.EXIT_OK, result.stderr
    assert result.stdout.strip() == f"never-say-it-twice {cli.plugin_version()}"


def test_bin_mem_is_executable() -> None:
    assert MEM.stat().st_mode & 0o111
