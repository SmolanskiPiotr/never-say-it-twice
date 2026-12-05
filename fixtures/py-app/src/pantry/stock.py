"""Stock levels per item. Prices are whole cents."""

from __future__ import annotations


class Stock:
    def __init__(self) -> None:
        self._levels: dict[str, int] = {}
        self._prices: dict[str, int] = {}

    def add(self, item: str, count: int, price_cents: int) -> None:
        if count <= 0:
            raise ValueError("count must be positive")
        name = item.strip().lower()
        self._levels[name] = self._levels.get(name, 0) + count
        self._prices[name] = price_cents

    def take(self, item: str, count: int) -> None:
        name = item.strip().lower()
        if self._levels.get(name, 0) < count:
            raise ValueError(f"not enough {name}")
        self._levels[name] -= count

    def level(self, item: str) -> int:
        return self._levels.get(item.strip().lower(), 0)

    def value_cents(self) -> int:
        return sum(self._levels[n] * self._prices[n] for n in self._levels)
