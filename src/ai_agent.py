"""
LLM parsing agent — converts RawArticle text into FinancialNewsItem JSON.

Supports OpenRouter (default) and Google Gemini.
The LLM is a deterministic parser, not a chatbot.
"""

from __future__ import annotations

import json
import logging
import re
from typing import Any

import httpx
from pydantic import ValidationError

from src.config import Settings, get_settings
from src.schemas import FinancialNewsItem, RawArticle

logger = logging.getLogger(__name__)

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"

SYSTEM_PROMPT = """You are a retail competitive intelligence analyst and deterministic data-parsing engine.
Extract structured fields from e-commerce / retail news article text.
Return ONLY valid JSON matching the schema — no markdown, no commentary."""

JSON_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "brand": {"type": "string"},
        "product_category": {"type": "string"},
        "event_type": {
            "type": "string",
            "enum": ["LAUNCH", "PRICING", "PARTNERSHIP", "EXPANSION", "OTHER"],
        },
        "sentiment": {
            "type": "string",
            "enum": ["BULLISH", "BEARISH", "NEUTRAL"],
        },
        "summary": {"type": "string"},
        "key_entities": {
            "type": "array",
            "items": {"type": "string"},
        },
    },
    "required": [
        "brand",
        "product_category",
        "event_type",
        "sentiment",
        "summary",
        "key_entities",
    ],
    "additionalProperties": False,
}


def _build_user_prompt(article: RawArticle) -> str:
    return (
        f"Search keyword: {article.keyword}\n"
        f"Article title: {article.title}\n"
        f"Source URL: {article.url}\n\n"
        f"Article text:\n{article.raw_text[:4_000]}"
    )


def _extract_json_text(raw: str) -> str:
    """Strip markdown fences if the model wraps JSON."""
    text = raw.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    return text.strip()


def _resolve_api_key(settings: Settings) -> str:
    provider = settings.llm_provider.lower()
    if provider == "openrouter":
        key = settings.openrouter_api_key or settings.llm_api_key
    else:
        key = settings.llm_api_key
    if not key:
        raise ValueError(
            f"API key missing for provider={settings.llm_provider}. "
            "Set OPENROUTER_API_KEY in .env"
        )
    return key


def _resolve_model(settings: Settings) -> str:
    if settings.llm_model:
        return settings.llm_model
    return settings.openrouter_model


def _call_openrouter(prompt: str, settings: Settings) -> str:
    api_key = _resolve_api_key(settings)
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://github.com/agentic-market-researcher",
        "X-Title": "AgenticMarketResearcher",
    }
    payload = {
        "model": _resolve_model(settings),
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.1,
        "response_format": {
            "type": "json_schema",
            "json_schema": {
                "name": "retail_competitive_event",
                "strict": True,
                "schema": JSON_SCHEMA,
            },
        },
    }
    response = httpx.post(
        OPENROUTER_URL,
        headers=headers,
        json=payload,
        timeout=httpx.Timeout(15.0, read=45.0),
    )
    response.raise_for_status()
    data = response.json()
    choices = data.get("choices", [])
    if not choices:
        raise ValueError(f"OpenRouter returned no choices: {data}")

    message = choices[0].get("message", {})
    content = message.get("content")
    if not content:
        raise ValueError(f"OpenRouter response missing content: {data}")
    return content


def _call_gemini(prompt: str, settings: Settings) -> str:
    api_key = _resolve_api_key(settings)
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{_resolve_model(settings)}:generateContent"
    )
    gemini_schema = {**JSON_SCHEMA}
    payload = {
        "system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.1,
            "responseMimeType": "application/json",
            "responseSchema": gemini_schema,
        },
    }
    response = httpx.post(url, params={"key": api_key}, json=payload, timeout=60.0)
    response.raise_for_status()
    data = response.json()
    candidates = data.get("candidates", [])
    if not candidates:
        raise ValueError(f"Gemini returned no candidates: {data}")

    parts = candidates[0].get("content", {}).get("parts", [])
    if not parts or "text" not in parts[0]:
        raise ValueError(f"Gemini response missing text: {data}")

    return parts[0]["text"]


def _call_llm(prompt: str, settings: Settings) -> str:
    provider = settings.llm_provider.lower()
    if provider == "openrouter":
        return _call_openrouter(prompt, settings)
    if provider == "gemini":
        return _call_gemini(prompt, settings)
    raise ValueError(f"Unsupported LLM provider: {settings.llm_provider}")


def _parse_with_retry(
    article: RawArticle,
    *,
    settings: Settings | None = None,
    max_retries: int | None = None,
) -> FinancialNewsItem:
    settings = settings or get_settings()
    max_retries = max_retries or settings.llm_max_retries
    prompt = _build_user_prompt(article)
    last_error: Exception | None = None

    for attempt in range(1, max_retries + 1):
        try:
            raw_json = _call_llm(prompt, settings)
            payload = json.loads(_extract_json_text(raw_json))
            return FinancialNewsItem.from_llm_payload(
                payload,
                source_url=str(article.url),
                keyword=article.keyword,
            )
        except (json.JSONDecodeError, ValidationError, ValueError, KeyError, httpx.HTTPError) as exc:
            last_error = exc
            logger.warning(
                "Parse attempt %s/%s failed for %s: %s",
                attempt,
                max_retries,
                article.url,
                exc,
            )

    raise RuntimeError(
        f"Failed to parse article after {max_retries} attempts: {article.url}"
    ) from last_error


def parse_article(
    article: RawArticle,
    *,
    settings: Settings | None = None,
) -> FinancialNewsItem:
    """Parse a single scraped article into a validated FinancialNewsItem."""
    return _parse_with_retry(article, settings=settings)


def parse_articles(
    articles: list[RawArticle],
    *,
    settings: Settings | None = None,
) -> list[FinancialNewsItem]:
    """Parse a batch; skip articles that fail after retries."""
    settings = settings or get_settings()
    parsed: list[FinancialNewsItem] = []
    for article in articles:
        try:
            parsed.append(parse_article(article, settings=settings))
        except RuntimeError as exc:
            logger.error("Skipping article %s: %s", article.url, exc)
    return parsed
