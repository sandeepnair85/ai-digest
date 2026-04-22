import re

from ai_digest.models import Article

AI_TERMS = {
    "ai", "llm", "llms", "gpt", "chatgpt",
    "claude", "gemini", "anthropic", "openai",
    "mistral", "llama", "qwen", "deepseek",
    "agent", "agents", "agentic",
    "rag", "diffusion", "generative",
    "neural", "transformer", "transformers",
    "embedding", "embeddings",
    "fine-tune", "fine-tuning", "finetune", "finetuning",
    "hallucination", "hallucinations",
    "multimodal", "mcp",
    "copilot", "codex",
    "ollama", "huggingface",
    "dall-e", "dalle", "sora", "midjourney", "whisper",
    "machine learning", "deep learning", "artificial intelligence",
    "large language model", "foundation model",
    "rlhf",
}

PROMO_PHRASES = {
    "challenge winners", "contest winners", "hackathon winners",
    "prize pool", "giveaway",
}

TRUSTED_PLATFORMS = {"reddit", "arxiv", "rss"}

_AI_PATTERN = re.compile(
    r"\b(?:" + "|".join(re.escape(t) for t in sorted(AI_TERMS, key=len, reverse=True)) + r")\b",
    re.IGNORECASE,
)


def _has_ai_term(text: str) -> bool:
    return bool(_AI_PATTERN.search(text))


def _is_promo(title: str) -> bool:
    low = title.lower()
    return any(p in low for p in PROMO_PHRASES)


def _should_keep(article: Article) -> bool:
    if _is_promo(article.title):
        return False
    if article.source_platform in TRUSTED_PLATFORMS:
        return True
    return _has_ai_term(article.title)


def filter_relevant(articles: list[Article]) -> list[Article]:
    return [a for a in articles if _should_keep(a)]
