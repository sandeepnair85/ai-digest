from ai_digest.models import Article, Category

CATEGORY_RULES: list[tuple[Category, set[str]]] = [
    (Category.HANDS_ON, {
        "tutorial", "guide", "how to", "how-to", "step by step", "step-by-step",
        "hands-on", "hands on", "workshop", "walkthrough", "build a", "building",
        "implement", "coding", "code along", "from scratch", "notebook", "colab",
        "exercise", "practice", "getting started", "beginner", "introduction to",
    }),
    (Category.DEVELOPMENT, {
        "release", "released", "launches", "launched", "announces", "announced",
        "new model", "open source", "open-source", "paper:", "arxiv", "research",
        "breakthrough", "benchmark", "state-of-the-art", "sota", "introduces",
        "we trained", "fine-tune", "fine-tuning", "published", "preprint",
    }),
    (Category.TREND, {
        "trend", "future of", "landscape", "industry", "market", "prediction",
        "opinion", "analysis", "implications", "impact", "ethics", "regulation",
        "policy", "survey", "review", "outlook", "state of",
        "comparison", "vs", "versus", "debate",
    }),
]


def _classify(text: str) -> Category:
    for category, keywords in CATEGORY_RULES:
        if any(kw in text for kw in keywords):
            return category
    return Category.GENERAL


def categorize_articles(articles: list[Article]) -> None:
    for article in articles:
        text = f"{article.title} {article.description} {' '.join(article.tags)}".lower()
        article.category = _classify(text)
