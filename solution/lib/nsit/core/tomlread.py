"""Reading TOML: the standard library's tomllib on Python 3.11+, the vendored tomli before that.

Both have the same API, so the rest of the code imports `loads` and `TOMLDecodeError` from here
and never cares which one is in use.
"""

from __future__ import annotations

import sys
from typing import Any

if sys.version_info >= (3, 11):
    import tomllib as _toml
else:
    import tomli as _toml

TOMLDecodeError = _toml.TOMLDecodeError
BACKEND = _toml.__name__


def loads(text: str) -> dict[str, Any]:
    """Parse TOML text. Raises TOMLDecodeError (a ValueError) on bad input."""
    return _toml.loads(text)
