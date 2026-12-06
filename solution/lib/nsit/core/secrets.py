"""The secret scanner: the gate every persistent write goes through (see design-notes.md).

A finding says *which field* and *what kind of secret* it looked like, and never holds the value:
nothing here puts a matched value into a return value, a message or an exception.

Two tiers (docs/design-notes.md, "Secrets"):
- HARD: near-certain, checked by pattern, refused with no way round it:
  known formats (API keys, tokens, private-key blocks, credentials in URLs, bearer tokens) and
  long random-looking strings (which skip git SHAs, UUIDs and identifiers).
- SOFT: a trigger, not a verdict. A secret word ("password", "token", ...) or a value assigned
  to a secret-looking name. Whether the text really holds a secret is a question of meaning, so
  `mem` stops and the session's Claude reviews that field before the write may go ahead.
  Regex can't judge prose like 'my password is "adam111"'; Claude can.

Saying *where* a secret lives ("STRIPE_KEY is read from .env") is fine; storing its value is not.
"""

from __future__ import annotations

import functools
import math
import re
from collections import Counter
from dataclasses import dataclass
from enum import Enum
from typing import Any, Mapping, Sequence

KNOWN_FORMATS: tuple[tuple[str, str], ...] = (
    ("an Anthropic API key", r"sk-ant-[A-Za-z0-9_-]{20,}"),
    ("an API key (sk-...)", r"\bsk-(?:proj-)?[A-Za-z0-9_-]{20,}"),
    ("a Stripe key", r"\b[rs]k_(?:live|test)_[A-Za-z0-9]{16,}"),
    ("a GitHub token", r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})"),
    ("an npm token", r"\bnpm_[A-Za-z0-9]{30,}"),
    ("an AWS access key id", r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
    ("a Slack token", r"\bxox[abprs]-[A-Za-z0-9-]{10,}"),
    ("a Google API key", r"\bAIza[0-9A-Za-z_-]{35}"),
    ("a private key", r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    ("a JSON web token", r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"),
    ("a URL with a password", r"[a-z][a-z0-9+.-]*://[^/\s:@]+:[^/\s@]+@"),
    ("a bearer token", r"[Bb]earer\s+[A-Za-z0-9._~+/-]{20,}"),
)

# Words that make a field worth a second look. Letters may not touch them on either side, so
# DB_PASSWORD and "passwords" match, but "monkey" or "tokenizer" don't. Nor does a word that is
# part of a path or file name (after a `/`, or before a `/` or a short `.ext`): `gen-tokens.js` and
# `~/.aws/credentials` say where something is, which may be stored (node-light.md, Bug 2).
SECRET_WORDS = re.compile(
    r"(?<![A-Za-z/])(?:"
    r"(?i:pass(?:word|wd|phrase|code)s?|pwd|tokens?|secrets?|credentials?"
    r"|(?:api|access|private|secret)[ _-]?keys?)"
    r"|PIN)(?![A-Za-z/]|\.[a-z][a-z0-9]{0,3}(?![A-Za-z0-9]))"
)

# NAME=value, NAME: value, NAME = "value"
ASSIGNMENT = re.compile(r"""\b([A-Za-z][A-Za-z0-9_.-]*)\s*[:=]\s*["']?([^\s"',;]+)""")
SECRET_NAME_PARTS = frozenset(
    {"key", "apikey", "token", "secret", "password", "passwd", "pwd", "credential", "credentials"}
)
# A value that only names where the secret comes from: $VAR, ${VAR}, <placeholder>, %VAR%.
PLACEHOLDER = re.compile(r"[$<{%].*")
ASSIGNED_VALUE_MIN_CHARS = 8
# camelCase names (apiKey, githubToken); "Key" must be capitalised so "monkey" doesn't count.
SECRET_SUFFIXES = ("token", "secret", "password")

# Random-looking strings. These are constants of the method, not user limits; they were measured
# (20,000 random samples each, against a list of real identifiers): the rule catches about 96% of
# random 24-character alphanumeric tokens, 99% of base64url tokens and all 32+ character hex
# tokens, while CamelCase and kebab-case names, versions, dates, git SHAs and UUIDs pass.
# Lowercase-plus-digits tokens are caught only about half the time; known formats and
# secret-looking assignments cover most of those.
TOKEN = re.compile(r"[A-Za-z0-9+/_=-]{24,}")
SEPARATORS = re.compile(r"[-_+/=]")
MIN_TOKEN_CHARS = 20  # after removing separators
MIN_NORMALISED_ENTROPY = 0.75  # entropy / the most a string of that length could have
MIN_CLASS_CHANGES = 0.4  # share of neighbours that switch between upper, lower and digit
HEX = re.compile(r"[0-9a-f]+|[0-9A-F]+")
HEX_MIN_CHARS = 32
HEX_ALPHABET = 16
TOKEN_ALPHABET = 64
GIT_SHA_LENGTHS = frozenset({40, 64})
UUID = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")


class Tier(str, Enum):
    HARD = "hard"  # refused, no way round it
    SOFT = "soft"  # stopped until Claude has reviewed the field's meaning


@dataclass(frozen=True)
class Finding:
    """Where a secret was seen, and what it looked like. Deliberately has no value."""

    field: str
    kind: str
    tier: Tier = Tier.HARD

    def __str__(self) -> str:
        if self.tier is Tier.SOFT:
            return f"{self.field}: mentions {self.kind}; check whether it holds a secret"
        return f"{self.field}: looks like {self.kind}"


def hard(findings: Sequence[Finding]) -> list[Finding]:
    return [f for f in findings if f.tier is Tier.HARD]


def soft(findings: Sequence[Finding]) -> list[Finding]:
    return [f for f in findings if f.tier is Tier.SOFT]


class Scanner:
    def __init__(self, extra_patterns: Sequence[str] = ()) -> None:
        """`extra_patterns` come from settings (secrets.extra_patterns) and only add checks."""
        self.formats = [(kind, re.compile(pattern)) for kind, pattern in KNOWN_FORMATS]
        for i, pattern in enumerate(extra_patterns):
            try:
                compiled = re.compile(pattern)
            except re.error:
                raise ValueError(
                    f"secrets.extra_patterns[{i}] is not a valid regular expression"
                ) from None
            self.formats.append((f"a secret (extra pattern {i + 1} in settings)", compiled))

    def scan_text(self, text: str, field: str) -> list[Finding]:
        hard_kinds = [kind for kind, pattern in self.formats if pattern.search(text)]
        if _random_token(text):
            hard_kinds.append("a long random string (a key or token?)")
        # Only fixed words from SECRET_WORDS are named; the text around them never is.
        words = sorted({m.group().lower() for m in SECRET_WORDS.finditer(text)})
        soft_kinds = [f'the word "{word}"' for word in words]
        if _secret_assignment(text):
            soft_kinds.append("a value assigned to a secret-looking name")
        return [Finding(field, kind, Tier.HARD) for kind in hard_kinds] + [
            Finding(field, kind, Tier.SOFT) for kind in soft_kinds
        ]

    def may_hold_secret(self, value: object) -> bool:
        """The rule for text no Claude will review (local state, the error log, a ledger entry
        Claude can't reword later): any finding, hard or soft, means it may hold a secret, so
        the caller drops it (docs/design-notes.md, "Secrets")."""
        return bool(self.scan(value))

    def scan(self, value: object, field: str = "") -> list[Finding]:
        """Scan every string in a value: nested tables and lists, keys included."""
        findings: list[Finding] = []
        self._walk(value, field, findings)
        return findings

    def _walk(self, value: object, where: str, findings: list[Finding]) -> None:
        if isinstance(value, str):
            findings.extend(self.scan_text(value, where))
        elif isinstance(value, Mapping):
            items: Mapping[Any, Any] = value
            for i, (key, item) in enumerate(items.items(), start=1):
                # A key that is a secret must not end up in a field path: name it by position.
                placeholder = _join(where, f"<key {i}>")
                key_findings = self.scan_text(str(key), placeholder)
                findings.extend(key_findings)
                child = placeholder if key_findings else _join(where, str(key))
                self._walk(item, child, findings)
        elif isinstance(value, (list, tuple)):
            for i, item in enumerate(value):
                self._walk(item, f"{where}[{i}]", findings)


@functools.lru_cache(maxsize=8)
def scanner(extra_patterns: tuple[str, ...] = ()) -> Scanner:
    """The scanner for these settings (`secrets.extra_patterns`), built once per process. Every
    caller gets its scanner here, so none forgets the person's extra patterns."""
    return Scanner(extra_patterns)


def _join(where: str, name: str) -> str:
    return f"{where}.{name}" if where else name


def _secret_assignment(text: str) -> bool:
    for match in ASSIGNMENT.finditer(text):
        name, value = match.group(1), match.group(2)
        parts = {p.lower() for p in re.split(r"[_.-]", name)}
        camel_secret = name.endswith(("Key", "KEY")) or name.lower().endswith(SECRET_SUFFIXES)
        if not parts & SECRET_NAME_PARTS and not camel_secret:
            continue
        if len(value) < ASSIGNED_VALUE_MIN_CHARS or PLACEHOLDER.fullmatch(value):
            continue
        if re.search(r"[0-9]", value) and re.search(r"[A-Za-z]", value):
            return True
    return False


def _random_token(text: str) -> bool:
    return any(_looks_random(m.group()) for m in TOKEN.finditer(text))


def _looks_random(token: str) -> bool:
    if UUID.search(token):
        return False
    chars = SEPARATORS.sub("", token)
    if len(chars) < MIN_TOKEN_CHARS or chars.isalpha() or chars.isdigit():
        return False
    if HEX.fullmatch(chars):
        return (
            len(chars) >= HEX_MIN_CHARS
            and len(chars) not in GIT_SHA_LENGTHS
            and _normalised_entropy(chars, HEX_ALPHABET) >= MIN_NORMALISED_ENTROPY
        )
    return (
        _normalised_entropy(chars, TOKEN_ALPHABET) >= MIN_NORMALISED_ENTROPY
        and _class_changes(chars) >= MIN_CLASS_CHANGES
    )


def _normalised_entropy(text: str, alphabet: int) -> float:
    counts = Counter(text)
    n = len(text)
    entropy = -sum(c / n * math.log2(c / n) for c in counts.values())
    return entropy / math.log2(min(n, alphabet))


def _class_changes(text: str) -> float:
    classes = ["u" if c.isupper() else "l" if c.islower() else "d" for c in text]
    return sum(a != b for a, b in zip(classes, classes[1:])) / (len(classes) - 1)
