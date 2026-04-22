from datetime import datetime, timezone

from ai_digest.categorizer import _classify, categorize_articles
from ai_digest.models import Article, Category


def test_hands_on_tutorial_keyword():
    assert _classify("a step-by-step tutorial on rag") == Category.HANDS_ON


def test_development_release_keyword():
    assert _classify("openai releases new model gpt-5") == Category.DEVELOPMENT


def test_trend_future_of_keyword():
    assert _classify("the future of ai landscape") == Category.TREND


def test_default_general():
    assert _classify("some random ai news") == Category.GENERAL


def test_first_match_wins_hands_on_beats_development():
    # Contains "guide" (HANDS_ON) and "released" (DEVELOPMENT); HANDS_ON is first in rules.
    assert _classify("a guide: gpt-5 released") == Category.HANDS_ON


def test_categorize_articles_uses_title_desc_tags():
    a = Article(
        title="Weekly AI roundup",
        url="http://example.com/x",
        source_platform="rss",
        published=datetime.now(timezone.utc),
        description="",
        tags=["tutorial"],
    )
    categorize_articles([a])
    assert a.category == Category.HANDS_ON
