from __future__ import annotations

import datetime as dt
import subprocess
import sys
from pathlib import Path

import pytest

from nsit.core import tomlread

SOLUTION = Path(__file__).resolve().parents[1] / "solution"
LIB = SOLUTION / "lib"
VENDOR = SOLUTION / "vendor"

SAMPLE = """
[[entry]]
id = "style-utc"
text = "Store every timestamp in UTC."
when_utc = 2026-12-04T12:13:37Z
scope = { paths = ["src/**"] }
"""


def test_uses_the_standard_library_when_it_can() -> None:
    expected = "tomllib" if sys.version_info >= (3, 11) else "tomli"
    assert expected == tomlread.BACKEND


@pytest.mark.skipif(sys.version_info >= (3, 11), reason="tomli is only used before 3.11")
def test_old_python_gets_the_vendored_copy() -> None:
    # In a clean interpreter (-I), with sys.path set the way bin/mem sets it. In this process
    # pytest may already have imported its own tomli, so checking here would prove nothing.
    code = (
        "import sys; sys.path[:0] = sys.argv[1:3]; "
        "from nsit.core import tomlread; import tomli; print(tomli.__file__)"
    )
    result = subprocess.run(
        [sys.executable, "-I", "-c", code, str(LIB), str(VENDOR)],
        capture_output=True,
        text=True,
        check=True,
    )
    assert VENDOR in Path(result.stdout.strip()).resolve().parents


def test_reads_entries() -> None:
    data = tomlread.loads(SAMPLE)
    (entry,) = data["entry"]
    assert entry["id"] == "style-utc"
    assert entry["scope"] == {"paths": ["src/**"]}
    assert entry["when_utc"] == dt.datetime(2026, 12, 4, 12, 13, 37, tzinfo=dt.timezone.utc)


def test_bad_toml_raises_a_value_error() -> None:
    with pytest.raises(tomlread.TOMLDecodeError):
        tomlread.loads("id = ")
    assert issubclass(tomlread.TOMLDecodeError, ValueError)
