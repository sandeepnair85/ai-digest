from datetime import datetime, timezone

from ai_digest.models import Article
from ai_digest.relevance import _has_ai_term, _is_promo, filter_relevant


def _make(platform: str, title: str) -> Article:
    return Article(
        title=title,
        url="http://example.com/x",
        source_platform=platform,
        published=datetime.now(timezone.utc),
    )


def test_trusted_platforms_pass_through_without_ai_term():
    a = _make("arxiv", "Bananas grow fast")
    b = _make("rss", "Sunday musings")
    c = _make("reddit", "Chicken recipes")
    assert filter_relevant([a, b, c]) == [a, b, c]


def test_filters_hn_without_ai_term():
    a = _make("hackernews", "GitHub Stacked PRs")
    assert filter_relevant([a]) == []


def test_filters_devto_without_ai_term():
    a = _make("devto", "Join the OpenClaw Challenge")
    assert filter_relevant([a]) == []


def test_filters_discovered_without_ai_term():
    a = _make("discovered", "A blog post about nothing in particular")
    assert filter_relevant([a]) == []


def test_keeps_hn_with_ai_term():
    a = _make("hackernews", "Codex for almost everything")
    assert filter_relevant([a]) == [a]


def test_keeps_devto_with_ai_term():
    a = _make("devto", "AI Doesn't Fix Weak Engineering")
    assert filter_relevant([a]) == [a]


def test_promo_phrase_filters_even_with_ai_term():
    a = _make("devto", "Notion MCP Challenge Winners announcement")
    assert filter_relevant([a]) == []


def test_prize_pool_is_promo():
    assert _is_promo("Join the contest: $1,200 Prize Pool!")


def test_word_boundary_ai_avoids_false_positive():
    assert _has_ai_term("a new chair design") is False
    assert _has_ai_term("hair salon report") is False


def test_gpt_matches_with_hyphen_suffix():
    assert _has_ai_term("GPT-5 is coming") is True


def test_multi_word_phrase_matches():
    assert _has_ai_term("machine learning breakthrough") is True
    assert _has_ai_term("a new large language model") is True


def test_case_insensitive():
    assert _has_ai_term("CLAUDE beats everything") is True
    assert _has_ai_term("ollama release notes") is True


def test_short_token_requires_word_boundary():
    assert _has_ai_term("the RAG pattern") is True
    assert _has_ai_term("a drag race") is False
