from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class Category(Enum):
    TREND = "AI Trend"
    DEVELOPMENT = "New Development"
    HANDS_ON = "Hands-On / Tutorial"
    GENERAL = "General AI"


@dataclass
class Article:
    title: str
    url: str
    source_platform: str  # "hackernews", "reddit", "devto", "arxiv", "rss", "discovered"
    published: datetime
    raw_upvotes: int = 0
    raw_comments: int = 0
    raw_views: int = 0
    description: str = ""
    authors: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    category: Category = Category.GENERAL
    normalized_score: float = 0.0
