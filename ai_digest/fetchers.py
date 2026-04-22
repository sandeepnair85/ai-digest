import time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone

import feedparser
import requests

from ai_digest.models import Article

HEADERS = {"User-Agent": "ai-digest/1.0 (CLI tool for AI article discovery)"}
WEEK_AGO = datetime.now(timezone.utc) - timedelta(days=7)


def _safe_get(url: str, timeout: int = 15) -> requests.Response | None:
    for attempt in range(2):
        try:
            resp = requests.get(url, headers=HEADERS, timeout=timeout)
            if resp.status_code == 429:
                time.sleep(2)
                continue
            resp.raise_for_status()
            return resp
        except requests.RequestException:
            if attempt == 0:
                time.sleep(1)
                continue
            return None
    return None


def fetch_hackernews() -> list[Article]:
    week_ago_ts = int(WEEK_AGO.timestamp())
    queries = ["artificial intelligence", "LLM", "machine learning", "GPT", "AI model"]
    articles = []
    seen_ids: set[str] = set()

    for query in queries:
        url = (
            f"https://hn.algolia.com/api/v1/search?"
            f"query={query}&tags=story"
            f"&numericFilters=created_at_i>{week_ago_ts},points>20"
            f"&hitsPerPage=30"
        )
        resp = _safe_get(url)
        if not resp:
            continue
        for hit in resp.json().get("hits", []):
            obj_id = hit["objectID"]
            if obj_id in seen_ids:
                continue
            seen_ids.add(obj_id)
            articles.append(Article(
                title=hit.get("title", ""),
                url=hit.get("url") or f"https://news.ycombinator.com/item?id={obj_id}",
                source_platform="hackernews",
                published=datetime.fromisoformat(hit["created_at"].replace("Z", "+00:00")),
                raw_upvotes=hit.get("points", 0),
                raw_comments=hit.get("num_comments", 0),
            ))
    return articles


def fetch_reddit() -> list[Article]:
    subreddits = ["artificial", "MachineLearning", "LocalLLaMA", "singularity"]
    articles = []
    for sub in subreddits:
        url = f"https://www.reddit.com/r/{sub}/top.json?t=week&limit=30"
        resp = _safe_get(url)
        if not resp:
            continue
        try:
            children = resp.json()["data"]["children"]
        except (KeyError, ValueError):
            continue
        for post in children:
            d = post["data"]
            created = datetime.fromtimestamp(d["created_utc"], tz=timezone.utc)
            if created < WEEK_AGO:
                continue
            articles.append(Article(
                title=d.get("title", ""),
                url=d.get("url") or f"https://reddit.com{d.get('permalink', '')}",
                source_platform="reddit",
                published=created,
                raw_upvotes=d.get("score", 0),
                raw_comments=d.get("num_comments", 0),
                description=(d.get("selftext") or "")[:300],
                tags=[sub],
            ))
    return articles


def fetch_devto() -> list[Article]:
    url = "https://dev.to/api/articles?tag=ai&top=7&per_page=30"
    resp = _safe_get(url)
    if not resp:
        return []
    articles = []
    for item in resp.json():
        published_str = item.get("published_at", "")
        if not published_str:
            continue
        articles.append(Article(
            title=item.get("title", ""),
            url=item.get("url", ""),
            source_platform="devto",
            published=datetime.fromisoformat(published_str.replace("Z", "+00:00")),
            raw_upvotes=item.get("positive_reactions_count", 0),
            raw_comments=item.get("comments_count", 0),
            description=item.get("description", ""),
            tags=item.get("tag_list", []),
        ))
    return articles


def fetch_arxiv() -> list[Article]:
    categories = ["cs.AI", "cs.CL", "cs.LG"]
    articles = []
    ns = {"atom": "http://www.w3.org/2005/Atom"}

    for i, cat in enumerate(categories):
        if i > 0:
            time.sleep(3)  # ArXiv requests delay between calls
        url = (
            f"https://export.arxiv.org/api/query?"
            f"search_query=cat:{cat}&sortBy=submittedDate&sortOrder=descending&max_results=15"
        )
        resp = _safe_get(url)
        if not resp:
            continue
        try:
            root = ET.fromstring(resp.text)
        except ET.ParseError:
            continue
        for entry in root.findall("atom:entry", ns):
            pub_el = entry.find("atom:published", ns)
            if pub_el is None or not pub_el.text:
                continue
            published = datetime.fromisoformat(pub_el.text.replace("Z", "+00:00"))
            if published < WEEK_AGO:
                continue
            link = entry.find("atom:link[@rel='alternate']", ns)
            title_el = entry.find("atom:title", ns)
            summary_el = entry.find("atom:summary", ns)
            articles.append(Article(
                title=(title_el.text or "").strip().replace("\n", " ") if title_el is not None else "",
                url=link.attrib["href"] if link is not None else "",
                source_platform="arxiv",
                published=published,
                description=(summary_el.text or "").strip()[:300] if summary_el is not None else "",
                authors=[
                    a.find("atom:name", ns).text
                    for a in entry.findall("atom:author", ns)
                    if a.find("atom:name", ns) is not None and a.find("atom:name", ns).text
                ],
            ))
    return articles


def fetch_rss_feeds(feed_urls: list[str]) -> list[Article]:
    articles = []
    for feed_url in feed_urls:
        try:
            feed = feedparser.parse(feed_url)
            for entry in feed.entries[:10]:
                if hasattr(entry, "published_parsed") and entry.published_parsed:
                    published = datetime(*entry.published_parsed[:6], tzinfo=timezone.utc)
                elif hasattr(entry, "updated_parsed") and entry.updated_parsed:
                    published = datetime(*entry.updated_parsed[:6], tzinfo=timezone.utc)
                else:
                    continue
                if published < WEEK_AGO:
                    continue
                articles.append(Article(
                    title=entry.get("title", ""),
                    url=entry.get("link", ""),
                    source_platform="rss",
                    published=published,
                    description=(entry.get("summary") or "")[:300],
                ))
        except Exception:
            continue
    return articles


def fetch_all_articles(rss_feeds: list[str]) -> list[Article]:
    articles: list[Article] = []
    fetchers = [
        fetch_hackernews,
        fetch_reddit,
        fetch_devto,
        fetch_arxiv,
        lambda: fetch_rss_feeds(rss_feeds),
    ]
    with ThreadPoolExecutor(max_workers=5) as pool:
        futures = [pool.submit(fn) for fn in fetchers]
        for future in as_completed(futures):
            try:
                articles.extend(future.result())
            except Exception:
                pass
    return articles
