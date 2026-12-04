"""Integration tests for the store: real files in a real temporary git repo."""

from __future__ import annotations

import datetime as dt
import os
import stat
import subprocess
import sys
import textwrap
import time
from pathlib import Path
from typing import Any

import pytest

from nsit.core import blocks as blocks_module
from nsit.core.model import Entry, Kind
from nsit.core.problems import Problem
from nsit.core.settings import Settings, State
from nsit.core.tomlwrite import render_entry
from nsit.core.validate import parse_entry
from nsit.io import files
from nsit.io.store import LOCK_NAME, Store

ROOT = Path(__file__).resolve().parents[1]
SETTINGS = Settings()
WHEN = dt.datetime(2026, 12, 4, 12, 13, 37, tzinfo=dt.timezone.utc)


def make(entry_id: str, kind: Kind = Kind.TOOLING, **changes: Any) -> Entry:
    raw: dict[str, Any] = {
        "id": entry_id,
        "text": f"Rule {entry_id}.",
        "why": "Because.",
        "said_by": "Piotr",
        "recorded_by": "Piotr",
        "when_utc": WHEN,
        "source": "said in passing",
    }
    raw.update(changes)
    entry, problems = parse_entry(kind, raw, SETTINGS)
    assert entry is not None, problems
    return entry


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    return tmp_path


@pytest.fixture
def store(repo: Path) -> Store:
    return Store(repo, SETTINGS)


def text_of(store: Store, kind: Kind = Kind.TOOLING) -> str:
    return store.path(kind).read_text(encoding="utf-8")


# --- add, replace, remove ----------------------------------------------------------------------


def test_add_to_an_empty_store(store: Store) -> None:
    result = store.add(make("first"))
    assert result.ok, result.problems
    assert result.path == store.path(Kind.TOOLING)
    assert text_of(store) == render_entry(make("first"))
    assert stat.S_IMODE(result.path.stat().st_mode) == files.NEW_FILE_MODE
    assert store.load(Kind.TOOLING).entries == (make("first"),)


def test_add_appends_after_one_blank_line_and_leaves_the_rest(store: Store) -> None:
    store.add(make("first"))
    before = text_of(store)
    assert store.add(make("second")).ok
    assert text_of(store) == before + "\n" + render_entry(make("second"))


def test_add_refuses_an_existing_id(store: Store) -> None:
    store.add(make("first"))
    before = text_of(store)
    result = store.add(make("first", text="Different."))
    assert not result.ok
    assert "already exists" in result.problems[0].message
    assert text_of(store) == before


HAND_WRITTEN = """\
# Tooling notes. Hand-formatted on purpose.

# Build with the script.
[[entry]]
id = "build"
text   = "Use ./build.sh."      # aligned by hand
why = "Two solutions at the root."
said_by = "Piotr"
recorded_by = "Piotr"
when_utc = 2026-12-04T12:13:37Z
source = "failure"
# end of build


[[entry]]
id    = "tests"
text  = "Use ./run-tests.sh."
why   = "No test framework."
said_by = "Piotr"
recorded_by = "Piotr"
when_utc = 2026-12-04T12:13:37Z
source = "failure"
"""


def write_hand(store: Store) -> None:
    store.dir.mkdir(parents=True, exist_ok=True)
    store.path(Kind.TOOLING).write_text(HAND_WRITTEN, encoding="utf-8")


def test_replace_swaps_one_entry_and_keeps_every_other_byte(store: Store) -> None:
    write_hand(store)
    new = make("build", text="Use ./build.sh, never plain dotnet build.")
    result = store.replace(new)
    assert result.ok
    written = store.load(Kind.TOOLING).entries[0]
    assert result.block == render_entry(written)
    after = text_of(store)
    head = HAND_WRITTEN.partition('[[entry]]\nid = "build"')[0]
    assert after.startswith(head + result.block)  # its leading comment kept
    assert after.endswith(HAND_WRITTEN[HAND_WRITTEN.index("# end of build") :])  # all after it
    assert written.text == new.text
    assert [r.text for r in written.rejected] == ["Use ./build.sh."]  # the old text, kept
    assert written.flips == 1


def test_replace_refuses_a_missing_id(store: Store) -> None:
    write_hand(store)
    result = store.replace(make("nope"))
    assert not result.ok
    assert "is not in tooling.toml" in result.problems[0].message
    assert text_of(store) == HAND_WRITTEN


def test_remove_drops_one_entry_with_its_comment(store: Store) -> None:
    write_hand(store)
    assert store.remove(Kind.TOOLING, "build").ok
    after = text_of(store)
    assert "Build with the script" not in after
    assert 'id    = "tests"' in after
    assert after.startswith("# Tooling notes. Hand-formatted on purpose.\n\n")
    assert [e.id for e in store.load(Kind.TOOLING).entries] == ["tests"]


def test_remove_a_missing_id_is_refused(store: Store) -> None:
    write_hand(store)
    assert not store.remove(Kind.TOOLING, "nope").ok
    assert text_of(store) == HAND_WRITTEN


def test_a_duplicate_id_blocks_replace_but_remove_takes_every_copy(store: Store) -> None:
    store.dir.mkdir(parents=True)
    one, other = render_entry(make("dup")), render_entry(make("other"))
    store.path(Kind.TOOLING).write_text(one + "\n" + other + "\n" + one, encoding="utf-8")
    assert store.copies(Kind.TOOLING, "dup") == 2
    result = store.replace(make("dup"))
    assert not result.ok
    assert "appears 2 times" in result.problems[0].message
    assert store.remove(Kind.TOOLING, "dup").ok
    assert [e.id for e in store.load(Kind.TOOLING).entries] == ["other"]


def test_a_file_that_does_not_split_is_never_edited(store: Store) -> None:
    store.dir.mkdir(parents=True)
    broken = '[[entry]]\nid = "a"\ntext = \n'
    store.path(Kind.TOOLING).write_text(broken, encoding="utf-8")
    result = store.add(make("first"))
    assert not result.ok
    assert "not valid TOML" in result.problems[0].message
    assert text_of(store) == broken


def test_permissions_are_kept(store: Store) -> None:
    store.add(make("first"))
    os.chmod(store.path(Kind.TOOLING), 0o600)
    store.add(make("second"))
    assert stat.S_IMODE(store.path(Kind.TOOLING).stat().st_mode) == 0o600


def test_a_crashed_writes_temp_file_is_cleaned_up(store: Store) -> None:
    store.add(make("first"))
    leftover = store.dir / f".tooling.toml.abc123{files.TEMP_SUFFIX}"
    leftover.write_text("half a file", encoding="utf-8")
    store.add(make("second"))
    assert not leftover.exists()


# --- read back, and roll back ------------------------------------------------------------------


def fail_second_split(monkeypatch: pytest.MonkeyPatch) -> None:
    """The edit's own split works; the read-back split after writing reports a problem."""
    real = blocks_module.split
    calls = {"n": 0}

    def split(text: str, file_name: str) -> Any:
        calls["n"] += 1
        if calls["n"] == 2:
            return None, [Problem(file_name, "", "simulated bad read-back")]
        return real(text, file_name)

    monkeypatch.setattr(blocks_module, "split", split)


def test_a_bad_read_back_restores_the_original(
    store: Store, monkeypatch: pytest.MonkeyPatch
) -> None:
    write_hand(store)
    fail_second_split(monkeypatch)
    result = store.add(make("third"))
    assert not result.ok
    assert result.problems[0].message == "simulated bad read-back"
    assert text_of(store) == HAND_WRITTEN


def test_a_bad_read_back_of_a_new_file_removes_it(
    store: Store, monkeypatch: pytest.MonkeyPatch
) -> None:
    fail_second_split(monkeypatch)
    assert not store.add(make("first")).ok
    assert not store.path(Kind.TOOLING).exists()


# --- loading -----------------------------------------------------------------------------------


def test_load_reports_bad_entries_and_keeps_good_ones(store: Store) -> None:
    store.add(make("good"))
    bad = render_entry(make("bad")).replace("when_utc = 2026-12-04T12:13:37Z", "when_utc = 1")
    path = store.path(Kind.TOOLING)
    path.write_text(path.read_text(encoding="utf-8") + "\n" + bad, encoding="utf-8")
    loaded = store.load(Kind.TOOLING)
    assert [e.id for e in loaded.entries] == ["good"]
    assert [(p.where, p.field) for p in loaded.problems] == [("bad", "when_utc")]


def test_load_all_on_a_repo_without_memory(store: Store) -> None:
    loaded = store.load_all()
    assert [k.kind for k in loaded] == list(Kind)
    assert all(k.entries == () and k.problems == () for k in loaded)


# --- the lock ----------------------------------------------------------------------------------


def test_a_held_lock_times_out(repo: Path) -> None:
    impatient = Store(repo, Settings(state=State(lock_timeout_s=1)))
    impatient.dir.mkdir(parents=True)
    with files.locked(impatient.dir / LOCK_NAME, timeout_s=1):
        started = time.monotonic()
        with pytest.raises(files.LockTimeout):
            impatient.add(make("first"))
        assert time.monotonic() - started < 3
    assert impatient.add(make("first")).ok  # free again once released


WRITER = textwrap.dedent(
    """
    import datetime as dt, sys
    sys.path[:0] = [sys.argv[1], sys.argv[2]]
    from pathlib import Path
    from nsit.core.model import Kind
    from nsit.core.settings import Settings
    from nsit.core.validate import parse_entry
    from nsit.io.store import Store

    repo, prefix, count = Path(sys.argv[3]), sys.argv[4], int(sys.argv[5])
    store = Store(repo, Settings())
    when = dt.datetime(2026, 12, 4, tzinfo=dt.timezone.utc)
    for i in range(count):
        raw = {"id": f"{prefix}-{i}", "text": "t", "why": "w", "said_by": "A",
               "recorded_by": "A", "when_utc": when, "source": "s"}
        entry, problems = parse_entry(Kind.TOOLING, raw, Settings())
        result = store.add(entry)
        assert result.ok, result.problems
    """
)


def test_two_processes_writing_at_once_lose_nothing(repo: Path) -> None:
    count = 15
    args = [str(ROOT / "solution" / "lib"), str(ROOT / "solution" / "vendor"), str(repo)]
    writers = [
        subprocess.Popen([sys.executable, "-I", "-c", WRITER, *args, prefix, str(count)])
        for prefix in ("left", "right")
    ]
    assert [w.wait(timeout=60) for w in writers] == [0, 0]
    loaded = Store(repo, SETTINGS).load(Kind.TOOLING)
    assert loaded.problems == ()
    ids = sorted(e.id for e in loaded.entries)
    assert ids == sorted(f"{p}-{i}" for p in ("left", "right") for i in range(count))
