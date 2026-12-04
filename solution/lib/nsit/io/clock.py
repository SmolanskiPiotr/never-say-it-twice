"""The only clock. Everything stored is UTC, to the second."""

from __future__ import annotations

import datetime as dt


def now_utc() -> dt.datetime:
    """The current time in UTC, without microseconds (stored times are whole seconds)."""
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
