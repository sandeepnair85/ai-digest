import argparse
from urllib.parse import urlparse

from rich.console import Console

from ai_digest.categorizer import categorize_articles
from ai_digest.display import render_sources, render_top_articles
from ai_digest.fetchers import fetch_all_articles
from ai_digest.relevance import filter_relevant
from ai_digest.scorer import score_and_rank
from ai_digest.sources import SourceManager


def _normalize_url(url: str) -> str:
    try:
        parsed = urlparse(url)
        host = parsed.netloc.lower()
        if host.startswith("www."):
            host = host[4:]
        path = parsed.path.rstrip("/")
        return f"{host}{path}"
    except Exception:
        return url


def _deduplicate(articles: list) -> list:
    seen: dict[str, object] = {}
    for a in articles:
        key = _normalize_url(a.url)
        if key not in seen or a.raw_upvotes > seen[key].raw_upvotes:
            seen[key] = a
    return list(seen.values())


def main():
    parser = argparse.ArgumentParser(
        prog="ai-digest",
        description="Top 10 AI articles from the past week, ranked by engagement",
    )
    parser.add_argument("--top", type=int, default=10, help="Number of articles to show (default: 10)")
    parser.add_argument(
        "--category",
        choices=["trend", "development", "hands-on", "all"],
        default="all",
        help="Filter by category",
    )
    parser.add_argument("--no-discover", action="store_true", help="Skip new source discovery")
    parser.add_argument("--sources", action="store_true", help="Show known sources and exit")
    args = parser.parse_args()

    console = Console()
    source_mgr = SourceManager()

    if args.sources:
        render_sources(
            source_mgr.rss_feeds,
            source_mgr.data.get("discovered_domains", []),
            console,
        )
        return

    # Fetch from all platforms
    with console.status("[bold green]Fetching AI articles from 5 platforms..."):
        articles = fetch_all_articles(source_mgr.rss_feeds)

    # Discover new sources
    if not args.no_discover:
        with console.status("[bold green]Discovering new sources via DuckDuckGo..."):
            discovered = source_mgr.discover_new_sources()
            articles.extend(discovered)

    if not articles:
        console.print("[bold red]No articles found. Check your internet connection.[/bold red]")
        return

    # Drop off-topic / promotional items from untrusted platforms (HN, Dev.to, discovered)
    articles = filter_relevant(articles)

    # Deduplicate
    articles = _deduplicate(articles)

    # Categorize
    categorize_articles(articles)

    # Score and rank
    ranked = score_and_rank(articles)

    # Filter by category
    category_map = {
        "trend": "TREND",
        "development": "DEVELOPMENT",
        "hands-on": "HANDS_ON",
    }
    if args.category != "all":
        target = category_map[args.category]
        ranked = [a for a in ranked if a.category.name == target]

    if not ranked:
        console.print("[yellow]No articles found for that category.[/yellow]")
        return

    # Display
    render_top_articles(ranked[:args.top], console)
    console.print(f"\n[dim]Total articles analyzed: {len(articles)}[/dim]")
