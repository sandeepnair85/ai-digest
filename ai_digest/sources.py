import json
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse


from ai_digest.models import Article

SOURCES_FILE = Path.home() / ".ai-digest" / "sources.json"

SEED_RSS_FEEDS = [
    "https://blog.openai.com/rss/",
    "https://deepmind.google/blog/rss.xml",
    "https://ai.meta.com/blog/rss/",
    "https://blogs.microsoft.com/ai/feed/",
    "https://blog.google/technology/ai/rss/",
    "https://huggingface.co/blog/feed.xml",
    "https://www.anthropic.com/rss.xml",
]

SEED_DOMAINS = {
    "openai.com", "deepmind.google", "huggingface.co",
    "arxiv.org", "ai.meta.com", "anthropic.com",
    "microsoft.com", "nvidia.com",
}

DISCOVERY_QUERIES = [
    "best AI articles this week",
    "new AI research developments",
    "AI tutorial hands-on guide",
    "large language model news",
]


def _extract_domain(url: str) -> str:
    try:
        parsed = urlparse(url)
        domain = parsed.netloc.lower()
        if domain.startswith("www."):
            domain = domain[4:]
        return domain
    except Exception:
        return ""


class SourceManager:
    def __init__(self, sources_file: Path = SOURCES_FILE):
        self.sources_file = sources_file
        self.data = self._load()

    def _load(self) -> dict:
        if self.sources_file.exists():
            with open(self.sources_file) as f:
                data = json.load(f)
            # Ensure seed feeds are always present
            existing_feeds = set(data.get("rss_feeds", []))
            for feed in SEED_RSS_FEEDS:
                if feed not in existing_feeds:
                    data.setdefault("rss_feeds", []).append(feed)
            return data
        return {
            "rss_feeds": list(SEED_RSS_FEEDS),
            "discovered_domains": [],
            "last_discovery": None,
        }

    def save(self) -> None:
        self.sources_file.parent.mkdir(parents=True, exist_ok=True)
        with open(self.sources_file, "w") as f:
            json.dump(self.data, f, indent=2)

    @property
    def rss_feeds(self) -> list[str]:
        return self.data.get("rss_feeds", [])

    def discover_new_sources(self) -> list[Article]:
        try:
            from ddgs import DDGS
        except ImportError:
            try:
                from duckduckgo_search import DDGS
            except ImportError:
                return []

        new_articles: list[Article] = []
        known = {d["domain"] for d in self.data.get("discovered_domains", [])}

        for query in DISCOVERY_QUERIES:
            try:
                results = DDGS().text(query, timelimit="w", max_results=10)
                for r in results:
                    url = r.get("href", "")
                    domain = _extract_domain(url)
                    if not domain:
                        continue

                    new_articles.append(Article(
                        title=r.get("title", ""),
                        url=url,
                        source_platform="discovered",
                        published=datetime.now().astimezone(),
                        description=r.get("body", "")[:300],
                    ))

                    if domain not in known and domain not in SEED_DOMAINS:
                        self.data.setdefault("discovered_domains", []).append({
                            "domain": domain,
                            "discovered_at": datetime.now().isoformat(),
                            "hit_count": 1,
                        })
                        known.add(domain)
                    else:
                        for d in self.data.get("discovered_domains", []):
                            if d["domain"] == domain:
                                d["hit_count"] = d.get("hit_count", 0) + 1
                                break
            except Exception:
                continue

        self.data["last_discovery"] = datetime.now().isoformat()
        self.save()
        return new_articles
