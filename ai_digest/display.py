import sys
from datetime import datetime

from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from ai_digest.models import Article


def _safe_text(text: str) -> str:
    """Strip characters that can't be encoded by the current terminal."""
    encoding = sys.stdout.encoding or "utf-8"
    return text.encode(encoding, errors="replace").decode(encoding)

CATEGORY_COLORS = {
    "AI Trend": "cyan",
    "New Development": "green",
    "Hands-On / Tutorial": "yellow",
    "General AI": "white",
}

PLATFORM_LABELS = {
    "hackernews": "HN",
    "reddit": "Reddit",
    "devto": "Dev.to",
    "arxiv": "ArXiv",
    "rss": "Blog",
    "discovered": "Web",
}


def render_top_articles(articles: list[Article], console: Console | None = None) -> None:
    console = console or Console()

    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    header = Panel(
        f"[bold white]Top {len(articles)} AI Articles This Week[/bold white]\n"
        f"[dim]Generated {now} | Sources: HN, Reddit, Dev.to, ArXiv, RSS, Web[/dim]",
        box=box.DOUBLE,
        style="bold blue",
    )
    console.print(header)

    for i, article in enumerate(articles, 1):
        cat_color = CATEGORY_COLORS.get(article.category.value, "white")
        platform = PLATFORM_LABELS.get(article.source_platform, "?")

        engagement_parts = []
        if article.raw_upvotes:
            engagement_parts.append(f"^{article.raw_upvotes}")
        if article.raw_comments:
            engagement_parts.append(f"{article.raw_comments} comments")
        engagement = " | ".join(engagement_parts) if engagement_parts else "n/a"

        title_text = _safe_text(article.title)
        meta = (
            f"[{cat_color}]{article.category.value}[/{cat_color}]"
            f"  [dim]|[/dim]  {platform}"
            f"  [dim]|[/dim]  Score: [bold green]{article.normalized_score:.2f}[/bold green]"
            f"  [dim]|[/dim]  {engagement}"
        )

        console.print()
        console.print(f"  [bold white]{i:>2}.[/bold white] [bold]{title_text}[/bold]")
        console.print(f"      [dim blue]{article.url}[/dim blue]")
        console.print(f"      {meta}")

    console.print()
    legend_parts = [f"[{c}]{name}[/{c}]" for name, c in CATEGORY_COLORS.items()]
    console.print(f"[dim]Categories: {' | '.join(legend_parts)}[/dim]")


def render_sources(rss_feeds: list[str], discovered_domains: list[dict],
                   console: Console | None = None) -> None:
    console = console or Console()

    console.print(Panel("[bold]Known Sources[/bold]", box=box.DOUBLE, style="bold blue"))
    console.print()

    console.print("[bold]RSS Feeds:[/bold]")
    for feed in rss_feeds:
        console.print(f"  [dim]-[/dim] {feed}")

    console.print()
    if discovered_domains:
        table = Table(title="Discovered Domains", box=box.SIMPLE)
        table.add_column("Domain", style="cyan")
        table.add_column("Hits", justify="right")
        table.add_column("Discovered", style="dim")
        for d in sorted(discovered_domains, key=lambda x: x.get("hit_count", 0), reverse=True):
            table.add_row(d["domain"], str(d.get("hit_count", 0)), d.get("discovered_at", "")[:10])
        console.print(table)
    else:
        console.print("[dim]No discovered domains yet. Run ai-digest to start discovering![/dim]")
