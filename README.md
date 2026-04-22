# ai-digest

A small command-line tool that curates the **top AI articles from the past week**, ranked by engagement. It pulls from Hacker News, Reddit, Dev.to, ArXiv and a set of curated RSS feeds, discovers new sources via DuckDuckGo, deduplicates, categorises and scores the results, then displays them in a nice terminal table.

## Features

- **5 platforms in parallel**: Hacker News, Reddit (`r/artificial`, `r/MachineLearning`, `r/LocalLLaMA`, `r/singularity`), Dev.to, ArXiv (`cs.AI`, `cs.CL`, `cs.LG`) and a seed list of vendor RSS feeds (OpenAI, DeepMind, Meta AI, Microsoft AI, Google AI, Hugging Face, Anthropic).
- **Source discovery**: weekly DuckDuckGo searches surface new domains; hit counts are tracked in `~/.ai-digest/sources.json`.
- **Engagement scoring**: `upvotes + comments * 2`, normalised per platform, weighted by platform trust, with a recency bonus for articles less than 48/96 hours old.
- **Categorisation**: keyword-based classification into *AI Trend*, *New Development*, *Hands-On / Tutorial*, or *General AI*.
- **Relevance filter**: articles from untrusted platforms (HN, Dev.to, discovered) must have an AI/ML term in the title; a promo blocklist drops contest/giveaway titles regardless of source.
- **Deduplication**: by normalised URL (strip `www.`, lowercase host, trim trailing slash).

## Requirements

- Python 3.10 or newer
- An internet connection (all fetches are live)

## Installation

Clone the repo and install it in editable mode:

```bash
git clone https://github.com/sandeepnair85/ai-digest.git
cd ai-digest
pip install -e .
```

For development (adds `pytest`):

```bash
pip install -e ".[dev]"
```

This registers the `ai-digest` console script on your `PATH`.

## Usage

Once installed, the simplest way is the console script, which works identically on every OS:

```bash
ai-digest
```

If you prefer not to install the package, two thin launcher scripts are bundled at the repo root:

### Windows

```cmd
ai-digest.bat
ai-digest.bat --top 20
ai-digest.bat --category hands-on
```

### Linux / macOS

```bash
chmod +x ./ai-digest.sh        # first time only
./ai-digest.sh
./ai-digest.sh --top 20
./ai-digest.sh --category hands-on
```

Both launchers just forward arguments to `python -m ai_digest`, so anything the CLI accepts works with either.

### CLI options

| Flag             | Default | Description                                           |
|------------------|---------|-------------------------------------------------------|
| `--top N`        | `10`    | Number of articles to show                            |
| `--category X`   | `all`   | Filter: `trend`, `development`, `hands-on`, or `all`  |
| `--no-discover`  | off     | Skip DuckDuckGo source discovery (faster, offline-ish)|
| `--sources`      | off     | Print known RSS feeds and discovered domains, then exit |

### Examples

```bash
ai-digest --top 15 --category development
ai-digest --no-discover
ai-digest --sources
```

## How it works

```
fetch (5 platforms, parallel)
   └─ discover new sources (DuckDuckGo, optional)
      └─ relevance filter (AI-term check + promo blocklist)
         └─ deduplicate by normalised URL
            └─ categorise by keyword
               └─ score + rank (per-platform normalisation × weight × recency bonus)
                  └─ render with Rich
```

Platform weights: `hackernews=1.0`, `reddit=0.8`, `devto=0.7`, `arxiv=0.6`, `rss=0.5`, `discovered=0.4`. Platforms without engagement data (ArXiv, RSS, discovered) receive a floor score of `0.45 × weight`.

## Project layout

```
ai_digest/
  cli.py          — entry point, arg parsing, orchestration
  models.py       — Article dataclass, Category enum
  fetchers.py     — HN / Reddit / Dev.to / ArXiv / RSS + parallel fetch_all_articles
  scorer.py       — per-platform normalisation, platform weights, recency bonus
  categorizer.py  — keyword classification
  relevance.py    — AI-topic filter + promo blocklist
  sources.py      — SourceManager (persists state in ~/.ai-digest/sources.json)
  display.py      — Rich terminal rendering
tests/            — pytest suite
ai-digest.bat     — Windows launcher
ai-digest.sh      — Linux/macOS launcher
```

## State

User state is persisted at `~/.ai-digest/sources.json`. Safe to delete — seed feeds will be recreated on the next run.

## Development

```bash
pip install -e ".[dev]"
python -m pytest          # run the test suite
python -m pytest -v       # verbose
```

## Contributing

Issues and pull requests are welcome. If you add a new platform fetcher, please also add a platform weight in `scorer.py` and a short test in `tests/`.

## License

Released under the [MIT License](LICENSE) — free to use, modify, and redistribute with attribution.
