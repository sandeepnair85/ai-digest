# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

Install (editable, with test deps):
```bash
pip install -e ".[dev]"
```

Run the CLI (any of these are equivalent):
```bash
ai-digest                    # installed console script
python -m ai_digest          # module form
./ai-digest.sh               # Linux/macOS launcher
ai-digest.bat                # Windows launcher
```

Test:
```bash
python -m pytest                          # full suite
python -m pytest tests/test_scorer.py     # single file
python -m pytest tests/test_scorer.py::test_name   # single test
python -m pytest -v                       # verbose
```

The CLI performs live HTTP fetches on every run; there is no offline/cached mode other than `--no-discover` (which only skips the DuckDuckGo discovery step).

## Architecture

The pipeline is a strict one-way flow driven by `cli.py:main`. Each stage mutates/filters the `Article` list from `models.py` and hands it to the next:

```
fetch_all_articles (fetchers.py, parallel ThreadPoolExecutor, 5 workers)
  └─ SourceManager.discover_new_sources (sources.py, DuckDuckGo, optional)
     └─ filter_relevant (relevance.py)
        └─ _deduplicate (cli.py, normalized URL as key)
           └─ categorize_articles (categorizer.py, in-place mutation)
              └─ score_and_rank (scorer.py, in-place + sort)
                 └─ render_top_articles (display.py, Rich)
```

Key cross-cutting concepts to understand before editing:

- **Platform trust tiers** are encoded in two places and must stay consistent:
  - `relevance.TRUSTED_PLATFORMS = {"reddit", "arxiv", "rss"}` — trusted platforms bypass the AI-term title check. Untrusted (`hackernews`, `devto`, `discovered`) must have an AI keyword in the title to survive `filter_relevant`.
  - `scorer.PLATFORM_WEIGHTS` — final score multiplier per platform. Any new platform added in `fetchers.py` **must** get a weight here or it silently falls back to `0.5`.
- **Two scoring paths** in `scorer.score_and_rank`:
  - Platforms in `NO_ENGAGEMENT_PLATFORMS = {"arxiv", "rss", "discovered"}` get a flat `FLOOR_SCORE (0.45) × weight` — they have no upvote/comment data.
  - Engagement platforms (HN, Reddit, Dev.to) get per-platform min-max normalized `(upvotes + comments*2)`, then multiplied by weight.
  - A recency multiplier (`×1.15` if <48h, `×1.05` if <96h) is applied after, so fresh low-engagement items can out-rank older high-engagement ones.
- **Deduplication key** is `host+path` with `www.` stripped and trailing `/` trimmed (`cli._normalize_url`). When duplicates exist, the one with higher `raw_upvotes` wins — so keep upvote data populated on new fetchers if possible.
- **State persistence**: `SourceManager` reads/writes `~/.ai-digest/sources.json`. Seed RSS feeds in `sources.SEED_RSS_FEEDS` are re-injected on every load, so removing one from the JSON file won't stick — edit the seed list in code instead.
- **Categorization is keyword-based** (`categorizer.CATEGORY_RULES`), evaluated in list order — first match wins. The order (HANDS_ON → DEVELOPMENT → TREND → GENERAL fallback) matters; moving a keyword between categories may re-categorize many existing articles.
- **Fetcher failures are swallowed** (`fetch_all_articles` catches per-future exceptions; `_safe_get` retries once on network errors). A dead platform produces an empty list, not a crash — check logs/output rather than assuming a silent empty result means "no articles."

## Adding a new platform

Per the README contract and the code's assumptions, a new fetcher needs three coordinated edits:
1. A fetch function in `fetchers.py` returning `list[Article]` with `source_platform` set to the new name.
2. An entry added to `fetch_all_articles`'s `fetchers` list.
3. A weight in `scorer.PLATFORM_WEIGHTS`. If the platform has no upvote/comment data, also add it to `NO_ENGAGEMENT_PLATFORMS`. If its titles can be trusted to be on-topic, add it to `relevance.TRUSTED_PLATFORMS`; otherwise the AI-term title filter will drop most of its articles.
4. Optionally, a label in `display.PLATFORM_LABELS` (defaults to `"?"`).
