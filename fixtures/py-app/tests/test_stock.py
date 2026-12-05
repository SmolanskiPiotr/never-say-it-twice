import pytest

from pantry.stock import Stock


def test_add_and_take() -> None:
    stock = Stock()
    stock.add("Rice", 3, 250)
    stock.take("rice", 1)
    assert stock.level("RICE") == 2


def test_cannot_take_more_than_there_is() -> None:
    stock = Stock()
    stock.add("beans", 1, 100)
    with pytest.raises(ValueError):
        stock.take("beans", 2)


def test_value_in_cents() -> None:
    stock = Stock()
    stock.add("rice", 2, 250)
    stock.add("beans", 3, 100)
    assert stock.value_cents() == 800
