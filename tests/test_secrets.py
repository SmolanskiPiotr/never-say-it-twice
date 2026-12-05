"""The secret scanner's corpus: what must be refused, and what must be allowed.

The sample secrets are fake, and they are built when the tests run, from pieces. No file in this
repo holds one whole, so ./check's secret scan and GitHub's push protection stay quiet, and no
real-looking key ever sits in git history.
"""

from __future__ import annotations

import random
import re
import string

import pytest

from nsit.core.secrets import KNOWN_FORMATS, Finding, Scanner, Tier, hard, soft

RNG = random.Random(20261204)  # noqa: S311  (fixed seed on purpose: the same fakes every run)


def rand(n: int, alphabet: str = string.ascii_letters + string.digits) -> str:
    return "".join(RNG.choice(alphabet) for _ in range(n))


UPPER_DIGITS = string.ascii_uppercase + string.digits

# HARD: refused outright, whatever the context.
HARD = [
    ("an Anthropic API key", "key is " + "sk-" + "ant-" + "api03-" + rand(40)),
    ("an API key (sk-...)", "sk-" + "proj-" + rand(40)),
    ("a Stripe key", "sk" + "_live_" + rand(24)),
    ("a GitHub token", "gh" + "p_" + rand(36)),
    ("a GitHub token", "github" + "_pat_" + rand(40)),
    ("an npm token", "npm" + "_" + rand(36)),
    ("an AWS access key id", "AK" + "IA" + rand(16, UPPER_DIGITS)),
    ("a Slack token", "xo" + "xb-" + rand(12, string.digits) + "-" + rand(24)),
    ("a Google API key", "AI" + "za" + rand(35)),
    ("a private key", "-----BEGIN " + "RSA PRIVATE" + " KEY-----\n" + rand(64)),
    ("a JSON web token", "ey" + "J" + rand(20) + ".ey" + "J" + rand(20) + "." + rand(20)),
    ("a URL with a password", "postgres://admin:" + "S3cr3t" + "Pass@db.example.com/app"),
    ("a bearer token", "Authorization: " + "Bear" + "er " + rand(32)),
    ("random string", "use this one: " + rand(32)),
    ("random string", rand(48, "0123456789abcdef")),  # hex, not a git SHA length
    ("random string", RNG.choice(["Q", "Z"]) + rand(40, string.ascii_letters + "0123456789-_")),
]

# SOFT: stopped for Claude's review. Some hold a secret, some don't: telling them apart is a
# question of meaning, which is exactly why these are not decided by a pattern.
SOFT = [
    'Store my password to this repo, please. It is "adam111"',  # the case that started this
    "my pwd is " + "letmein",
    "The PIN for the test card is " + "4242",
    "Wi-Fi passphrase: " + "correct horse battery staple",
    "STRIPE_KEY=" + "abc123def456",
    "password: " + "hunter2xyz",
    "apiKey = '" + "a1b2c3d4e5f6" + "'",
    "DB_PASSWORD=" + "correct7horse",
    # ...and ones a review lets through:
    "The password is stored in .env.",
    'Rename the "password" column to "pw_hash".',
    "The token is read from Vault at start-up.",
    "Bearer tokens are checked in AuthMiddleware.",
    "Set API_KEY=${API_KEY} in CI",
    "API_TOKEN=$API_TOKEN",
    "token: <your-token-here>",
    "rotate the tokens.",  # a sentence's full stop is not a file extension
    "mysql --password " + "hunter22x",
    "my password." + "Hunter2",
    "secrets.example.toml",  # too long for an extension: asked about, like any other word
]

# CLEAN: no finding at all.
CLEAN = [
    "STRIPE_KEY is read from .env",
    "sort_key = title",
    "cache_key=books_by_title",
    "monkey=banana12345",
    "The tokenizer splits on whitespace.",
    "Pin the SDK version in global.json.",
    "commit 3f2a9c4e1b7d8a6f5e4d3c2b1a0f9e8d7c6b5a49",  # a git SHA
    "sha256 " + "9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08",
    "id 123e4567-e89b-12d3-a456-426614174000",  # a UUID
    "Net10ApplicationBuilderOptions",
    "BookshelfApiControllers2026v1",
    "CataloguePageRendererTests2026",
    "DOTNET_CLI_TELEMETRY_OPTOUT_2026",
    "ISO8601DateTimeFormatterV2Utc",
    "bookshelf-api-integration-tests-2026",
    "migrations-append-only-since-v2",
    "x86_64-unknown-linux-gnu-2026",
    "2026-12-04T12-13-37Z-release",
    "src/Bookshelf.Api/CataloguePage.cs",
    "Microsoft.AspNetCore.Mvc.Testing8",
    r"^dotnet\s+build\s+DemoApp\.slnx$",
    "Never edit a merged migration; add a new one.",
    "https://example.com/docs/page?x=1",
    "https://user@example.com/repo.git",
    "Zażółć gęślą jaźń: nie zmieniaj tego pliku.",
    "The servers run in three time zones, so store UTC.",
    "Pneumonoultramicroscopicsilicovolcanoconiosis1",
    # Part of a path or file name: where something is, not a secret (node-light.md, Bug 2).
    "node scripts/gen-tokens.js && node --test",
    "src/generated/tokens.js is gitignored",
    "The AWS keys are read from ~/.aws/credentials",
    "cat config/secrets.toml",
    "ls secrets/",
]


@pytest.mark.parametrize(("kind", "text"), HARD)
def test_hard(kind: str, text: str) -> None:
    found = hard(Scanner().scan_text(text, "why"))
    assert any(kind in f.kind for f in found), f"not caught: {kind}"


@pytest.mark.parametrize("text", SOFT)
def test_soft(text: str) -> None:
    findings = Scanner().scan_text(text, "why")
    assert hard(findings) == []
    assert soft(findings), f"no review asked for: {text}"


@pytest.mark.parametrize("text", CLEAN)
def test_clean(text: str) -> None:
    assert Scanner().scan_text(text, "why") == []


HARD_KINDS = {kind for kind, _ in KNOWN_FORMATS} | {"a long random string (a key or token?)"}
SOFT_KIND = re.compile(r'the word "[a-z _-]+"|a value assigned to a secret-looking name')


@pytest.mark.parametrize("text", [t for _, t in HARD] + SOFT)
def test_a_finding_never_holds_the_value(text: str) -> None:
    # A Finding holds the field name we passed in, a fixed description and its tier. Soft
    # findings may name the secret word they saw ("password"), never the text around it.
    for finding in Scanner().scan_text(text, "why"):
        assert set(vars(finding)) == {"field", "kind", "tier"}
        assert finding.field == "why"
        if finding.tier is Tier.HARD:
            assert finding.kind in HARD_KINDS
        else:
            assert SOFT_KIND.fullmatch(finding.kind), finding.kind


def test_soft_finding_text() -> None:
    (finding,) = Scanner().scan_text(SOFT[0], "text")
    assert str(finding) == 'text: mentions the word "password"; check whether it holds a secret'


def test_findings_name_the_field_inside_nested_values() -> None:
    secret = "gh" + "p_" + rand(36)
    raw = {
        "id": "deploy",
        "scope": {"task": f"deploying with {secret}"},
        "rejected": [{"text": "x", "why": f"token {secret}"}],
        "anchors": ["ok", secret],
    }
    fields = sorted({f.field for f in Scanner().scan(raw)})
    assert fields == ["anchors[1]", "rejected[0].why", "scope.task"]


def test_a_secret_key_is_named_by_position_not_by_its_text() -> None:
    secret = "AK" + "IA" + rand(16, UPPER_DIGITS)
    findings = Scanner().scan({"id": "x", "extra": {secret: "value"}})
    assert [(f.field, f.kind) for f in findings] == [("extra.<key 1>", "an AWS access key id")]
    assert all(secret not in str(f) for f in findings)


def test_extra_patterns_from_settings_add_checks() -> None:
    sample = "ACME-" + rand(20, string.digits)
    assert Scanner().scan_text(sample, "text") == []
    findings = Scanner(["ACME-[0-9]{20}"]).scan_text(sample, "text")
    assert [f.kind for f in findings] == ["a secret (extra pattern 1 in settings)"]


def test_extra_patterns_cannot_remove_built_in_checks() -> None:
    sample = "gh" + "p_" + rand(36)
    assert Scanner(["nothing-matches-this"]).scan_text(sample, "text")


def test_a_bad_extra_pattern_is_reported_by_position() -> None:
    with pytest.raises(ValueError, match=r"extra_patterns\[1\]"):
        Scanner(["ok", "("])


def test_finding_text() -> None:
    assert str(Finding("why", "a GitHub token")) == "why: looks like a GitHub token"
