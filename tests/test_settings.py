from __future__ import annotations

from typing import Any

import pytest

from nsit.core import settings, tomlread
from nsit.core.settings import Settings


def test_defaults_without_a_file() -> None:
    loaded, problems = settings.load({})
    assert problems == []
    assert loaded == Settings()
    assert loaded.budgets.principle == 10
    assert loaded.limits.text_max_chars == 200
    assert loaded.session_start.max_tokens == 1500


def test_a_file_overrides_only_what_it_names() -> None:
    raw = tomlread.loads(
        """
[budgets]
principle = 5

[capture]
keywords = ["never", "always"]
"""
    )
    loaded, problems = settings.load(raw)
    assert problems == []
    assert loaded.budgets.principle == 5
    assert loaded.budgets.gotcha == Settings().budgets.gotcha
    assert loaded.capture.keywords == ("never", "always")
    assert loaded.limits == Settings().limits


def test_extra_secret_patterns_add_to_the_built_in_ones() -> None:
    loaded, problems = settings.load({"secrets": {"extra_patterns": ["ACME_[A-Z0-9]{20}"]}})
    assert problems == []
    assert loaded.secrets.extra_patterns == ("ACME_[A-Z0-9]{20}",)


@pytest.mark.parametrize(
    ("raw", "field"),
    [
        ({"budgets": {"principal": 5}}, "budgets.principal"),  # a typo
        ({"nonsense": 1}, "nonsense"),
        ({"budgets": 5}, "budgets"),
        ({"budgets": {"principle": 0}}, "budgets.principle"),
        ({"budgets": {"principle": -3}}, "budgets.principle"),
        ({"budgets": {"principle": True}}, "budgets.principle"),
        ({"budgets": {"principle": "10"}}, "budgets.principle"),
        ({"capture": {"keywords": "never"}}, "capture.keywords"),
        ({"capture": {"keywords": ["never", ""]}}, "capture.keywords"),
        ({"gotchas": {"sweep": "everything"}}, "gotchas.sweep"),
        ({"gotchas": {"sweep": 3}}, "gotchas.sweep"),
    ],
)
def test_bad_values_are_reported_and_the_default_kept(raw: dict[str, Any], field: str) -> None:
    loaded, problems = settings.load(raw)
    assert [p.field for p in problems] == [field]
    assert all(p.where == "settings.toml" for p in problems)
    assert loaded == Settings()


def test_good_values_survive_next_to_bad_ones() -> None:
    loaded, problems = settings.load({"budgets": {"principle": 0, "gotcha": 12}})
    assert len(problems) == 1
    assert loaded.budgets.gotcha == 12
    assert loaded.budgets.principle == Settings().budgets.principle


def test_a_word_setting_takes_one_of_its_choices() -> None:
    loaded, problems = settings.load({"gotchas": {"sweep": "long_turns"}})
    assert problems == []
    assert loaded.gotchas.sweep == "long_turns"
    _, problems = settings.load({"gotchas": {"sweep": "everything"}})
    assert "must be one of failures, long_turns, all_turns" in problems[0].message
