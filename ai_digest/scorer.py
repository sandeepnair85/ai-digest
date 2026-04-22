from collections import defaultdict
from datetime import datetime, timezone

from ai_digest.models import Article

PLATFORM_WEIGHTS = {
    "hackernews": 1.0,
    "reddit": 0.8,
    "devto": 0.7,
    "arxiv": 0.6,
    "rss": 0.5,
    "discovered": 0.4,
}

FLOOR_SCORE = 0.45
NO_ENGAGEMENT_PLATFORMS = {"arxiv", "rss", "discovered"}


def score_and_rank(articles: list[Article]) -> list[Article]:
    by_platform: dict[str, list[Article]] = defaultdict(list)
    for a in articles:
        by_platform[a.source_platform].append(a)

    for platform, group in by_platform.items():
        weight = PLATFORM_WEIGHTS.get(platform, 0.5)

        if platform in NO_ENGAGEMENT_PLATFORMS:
            for a in group:
                a.normalized_score = FLOOR_SCORE * weight
            continue

        raw_scores: list[tuple[Article, float]] = []
        for a in group:
            raw = a.raw_upvotes + (a.raw_comments * 2)
            raw_scores.append((a, raw))

        if not raw_scores:
            continue

        max_raw = max(r for _, r in raw_scores)
        min_raw = min(r for _, r in raw_scores)
        spread = max_raw - min_raw if max_raw != min_raw else 1.0

        for article, raw in raw_scores:
            percentile = (raw - min_raw) / spread
            article.normalized_score = percentile * weight

    # Recency bonus
    now = datetime.now(timezone.utc)
    for a in articles:
        age_hours = (now - a.published).total_seconds() / 3600
        if age_hours < 48:
            a.normalized_score *= 1.15
        elif age_hours < 96:
            a.normalized_score *= 1.05

    articles.sort(key=lambda a: a.normalized_score, reverse=True)
    return articles
