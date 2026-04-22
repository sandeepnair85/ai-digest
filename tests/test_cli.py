from datetime import datetime, timezone

from ai_digest.cli import _deduplicate, _normalize_url
from ai_digest.models import Article


def _make(url: str, upvotes: int = 0) -> Article:
    return Article(
        title="t",
        url=url,
        source_platform="hackernews",
        published=datetime.now(timezone.utc),
        raw_upvotes=upvotes,
    )


def test_normalize_url_strips_www():
    assert _normalize_url("http://www.example.com/x") == "example.com/x"


def test_normalize_url_lowercases_host():
    assert _normalize_url("https://EXAMPLE.com/Path") == "example.com/Path"


def test_normalize_url_strips_trailing_slash():
    assert _normalize_url("http://example.com/x/") == "example.com/x"


def test_normalize_url_host_only():
    assert _normalize_url("http://www.example.com/") == "example.com"


def test_dedupe_keeps_higher_upvote_variant():
    low = _make("http://example.com/x", upvotes=100)
    high = _make("http://www.example.com/x", upvotes=500)
    result = _deduplicate([low, high])
    assert len(result) == 1
    assert result[0] is high


def test_dedupe_preserves_distinct_urls():
    a = _make("http://example.com/a", upvotes=10)
    b = _make("http://example.com/b", upvotes=20)
    assert len(_deduplicate([a, b])) == 2


def test_dedupe_normalizes_trailing_slash():
    a = _make("http://example.com/x", upvotes=10)
    b = _make("http://example.com/x/", upvotes=50)
    result = _deduplicate([a, b])
    assert len(result) == 1
    assert result[0] is b
