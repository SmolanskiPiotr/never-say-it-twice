"""A warm-up cache filled by a background thread."""

from __future__ import annotations

import random
import threading
import time


class WarmCache:
    def __init__(self) -> None:
        self._data: dict[str, int] = {}
        self._thread = threading.Thread(target=self._fill, daemon=True)

    def start(self) -> None:
        self._thread.start()

    def _fill(self) -> None:
        time.sleep(random.choice((0.01, 0.01, 0.2)))  # the disk is sometimes slow
        self._data["ready"] = 1

    def get(self, key: str) -> int | None:
        return self._data.get(key)
