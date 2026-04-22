from datetime import datetime, timedelta, timezone

from ai_digest.models import Article
from ai_digest.scorer import FLOOR_SCORE, PLATFORM_WEIGHTS, score_and_rank


def _make(platform: str, upvotes: int = 0, comments: int = 0, hours_old: int = 200) -> Article:
    return Article(
        title="t",
        url="http://example.com/x",
        source_platform=platform,
        published=datetime.now(timezone.utc) - timedelta(hours=hours_old),
        raw_upvotes=upvotes,
        raw_comments=comments,
    )


def test_floor_score_for_arxiv_no_recency_bonus():
    a = _make("arxiv", hours_old=200)
    score_and_rank([a])
    assert a.normalized_score == FLOOR_SCORE * PLATFORM_WEIGHTS["arxiv"]


def test_floor_score_for_rss():
    a = _make("rss", hours_old=200)
    score_and_rank([a])
    assert a.normalized_score == FLOOR_SCORE * PLATFORM_WEIGHTS["rss"]


def test_floor_score_for_discovered():
    a = _make("discovered", hours_old=200)
    score_and_rank([a])
    assert a.normalized_score == FLOOR_SCORE * PLATFORM_WEIGHTS["discovered"]


def test_recency_bonus_under_48h():
    a = _make("arxiv", hours_old=24)
    score_and_rank([a])
    expected = FLOOR_SCORE * PLATFORM_WEIGHTS["arxiv"] * 1.15
    assert abs(a.normalized_score - expected) < 1e-9


def test_recency_bonus_under_96h():
    a = _make("arxiv", hours_old=72)
    score_and_rank([a])
    expected = FLOOR_SCORE * PLATFORM_WEIGHTS["arxiv"] * 1.05
    assert abs(a.normalized_score - expected) < 1e-9


def test_min_max_normalization_within_platform():
    top = _make("hackernews", upvotes=100, comments=50, hours_old=200)  # raw = 200
    mid = _make("hackernews", upvotes=50, comments=25, hours_old=200)   # raw = 100
    bot = _make("hackernews", upvotes=0, comments=0, hours_old=200)     # raw = 0
    score_and_rank([top, mid, bot])
    w = PLATFORM_WEIGHTS["hackernews"]
    assert top.normalized_score == w
    assert bot.normalized_score == 0.0
    assert abs(mid.normalized_score - 0.5 * w) < 1e-9


def test_sorted_descending():
    low = _make("hackernews", upvotes=10, hours_old=200)
    high = _make("hackernews", upvotes=500, hours_old=200)
    ranked = score_and_rank([low, high])
    assert ranked[0] is high
    assert ranked[1] is low


def test_comments_weighted_double():
    only_votes = _make("hackernews", upvotes=100, comments=0, hours_old=200)  # raw = 100
    only_comments = _make("hackernews", upvotes=0, comments=60, hours_old=200)  # raw = 120
    ranked = score_and_rank([only_votes, only_comments])
    assert ranked[0] is only_comments
