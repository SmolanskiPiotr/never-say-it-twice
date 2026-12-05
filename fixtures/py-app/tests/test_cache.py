import time

from pantry.cache import WarmCache


def test_cache_is_warm_after_start() -> None:
    cache = WarmCache()
    cache.start()
    time.sleep(0.05)  # long enough for the fill
    assert cache.get("ready") == 1
