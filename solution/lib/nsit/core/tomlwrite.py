"""The canonical TOML writer: one Entry becomes one `[[entry]]` block, always written the same way.

Canonical form:
- the `[[entry]]` header, then one key per line, in the order of FIELD_ORDER;
- fields at their default (no scope, no anchors, strength "remind", flips 0, no rejected) are left
  out;
- scope, trigger and expires are inline tables; rejected is an array with one inline table per
  line;
- timestamps are UTC with a trailing Z;
- a string with a backslash (a regex, usually) is a 'literal string' when that is possible, so
  it reads exactly as typed; every other string is a "basic string" with escapes;
- fields this version doesn't know come last, sorted by name, so they are never lost;
- the block ends with exactly one newline.

Parsing a canonical block and writing it again gives the same bytes (tests/test_tomlwrite.py).
Only the block being changed is ever written; the rest of a file is never reformatted.
"""

from __future__ import annotations

import datetime as dt
import math
import re
from typing import Any, Callable, Mapping

from nsit.core.model import Entry, Expiry, ExpiryKind, Rejected, Scope, Strength

HEADER = "[[entry]]\n"
BARE_KEY = re.compile(r"[A-Za-z0-9_-]+")
ESCAPES = {
    '"': '\\"',
    "\\": "\\\\",
    "\b": "\\b",
    "\t": "\\t",
    "\n": "\\n",
    "\f": "\\f",
    "\r": "\\r",
}
# Literal strings can't hold a single quote or any control character except tab.
LITERAL_FORBIDDEN = re.compile(r"['\x00-\x08\x0a-\x1f\x7f]")


def render_entry(entry: Entry) -> str:
    lines = [f"{key} = {value}" for key, value in _fields(entry)]
    lines += [f"{_key(key)} = {render_value(entry.extra[key])}" for key in sorted(entry.extra)]
    return HEADER + "".join(line + "\n" for line in lines)


def _fields(entry: Entry) -> list[tuple[str, str]]:
    fields = [
        ("id", _str(entry.id)),
        ("text", _str(entry.text)),
        ("why", _str(entry.why)),
        ("said_by", _str(entry.said_by)),
        ("recorded_by", _str(entry.recorded_by)),
        ("when_utc", _datetime(entry.when_utc)),
        ("source", _str(entry.source)),
    ]
    if not entry.scope.is_empty:
        fields.append(("scope", _scope(entry.scope)))
    if entry.anchors:
        fields.append(("anchors", render_value(list(entry.anchors))))
    if entry.trigger is not None:
        fields.append(("trigger", _inline({entry.trigger.kind.value: entry.trigger.pattern})))
    if entry.strength is not Strength.REMIND:
        fields.append(("strength", _str(entry.strength.value)))
    if entry.check is not None:
        fields.append(("check", _str(entry.check)))
    if entry.expires is not None:
        fields.append(("expires", _expiry(entry.expires)))
    if entry.flips:
        fields.append(("flips", str(entry.flips)))
    if entry.rejected:
        fields.append(("rejected", _rejected(entry.rejected)))
    return fields


def _scope(scope: Scope) -> str:
    table: dict[str, Any] = {}
    if scope.paths:
        table["paths"] = list(scope.paths)
    if scope.content is not None:
        table["content"] = scope.content
    if scope.task is not None:
        table["task"] = scope.task
    if scope.committed_only:
        table["committed_only"] = True
    return _inline(table)


def _expiry(expiry: Expiry) -> str:
    if expiry.kind is ExpiryKind.FILE_CONTAINS:
        return _inline({expiry.kind.value: {"path": expiry.path, "text": expiry.value}})
    return _inline({expiry.kind.value: expiry.value})


def _rejected(rejected: tuple[Rejected, ...]) -> str:
    rows = [
        "  " + _inline({"text": r.text, "when_utc": r.when_utc, "why": r.why, "by": r.by}) + ",\n"
        for r in rejected
    ]
    return "[\n" + "".join(rows) + "]"


def render_value(value: object) -> str:
    """Any TOML value, on one line (arrays of tables excepted: see _rejected)."""
    for types, render in _RENDERERS:
        if isinstance(value, types):
            return render(value)
    raise TypeError(f"can't write {type(value).__name__} as TOML")


def _array(values: list[Any]) -> str:
    return "[" + ", ".join(render_value(v) for v in values) + "]"


def _inline(table: Mapping[str, Any]) -> str:
    if not table:
        return "{}"
    return "{ " + ", ".join(f"{_key(k)} = {render_value(v)}" for k, v in table.items()) + " }"


def _key(key: str) -> str:
    return key if BARE_KEY.fullmatch(key) else _basic(key)


def _str(value: str) -> str:
    if "\\" in value and not LITERAL_FORBIDDEN.search(value):
        return f"'{value}'"
    return _basic(value)


def _basic(value: str) -> str:
    out = []
    for ch in value:
        if ch in ESCAPES:
            out.append(ESCAPES[ch])
        elif ch < " " or ch == "\x7f":
            out.append(f"\\u{ord(ch):04X}")
        else:
            out.append(ch)
    return '"' + "".join(out) + '"'


def _datetime(value: dt.datetime) -> str:
    if value.tzinfo is not None and value.utcoffset() == dt.timedelta(0):
        text = value.replace(tzinfo=None).isoformat()
        return text + "Z"
    return value.isoformat()  # only for unknown fields: stored times are validated as UTC


def _float(value: float) -> str:
    if math.isnan(value):
        return "nan"
    if math.isinf(value):
        return "inf" if value > 0 else "-inf"
    return repr(value)


# First match wins, so the order matters: bool before int (bool is an int in Python), and
# datetime before date (a datetime is a date).
_RENDERERS: list[tuple[type | tuple[type, ...], Callable[[Any], str]]] = [
    (bool, lambda v: "true" if v else "false"),
    (int, str),
    (float, _float),
    (str, _str),
    (dt.datetime, _datetime),
    ((dt.date, dt.time), lambda v: v.isoformat()),
    (list, _array),
    (dict, _inline),
]
