"""Pydantic schemas shared across the pipeline."""

from datetime import datetime, timezone
from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field, HttpUrl


class Sentiment(str, Enum):
    BULLISH = "BULLISH"
    BEARISH = "BEARISH"
    NEUTRAL = "NEUTRAL"


class RawArticle(BaseModel):
    """Messy scraped news article — input to the LLM parser (Phase 3)."""

    keyword: str = Field(description="Search keyword used to discover this article")
    title: str = Field(min_length=1)
    url: HttpUrl
    raw_text: str = Field(min_length=50, description="Unstructured article body text")
    scraped_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class FinancialNewsItem(BaseModel):
    """Structured financial news record — output of the LLM parser (Phase 3)."""

    company: str = Field(min_length=1)
    ticker: str | None = Field(default=None, description="Null for private companies")
    sentiment: Literal["BULLISH", "BEARISH", "NEUTRAL"]
    summary: str = Field(min_length=10)
    key_entities: list[str] = Field(min_length=1)
    source_url: str | None = None
    keyword: str | None = None
    parsed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @classmethod
    def from_llm_payload(
        cls,
        payload: dict,
        *,
        source_url: str | None = None,
        keyword: str | None = None,
    ) -> "FinancialNewsItem":
        key_entities = payload.get("key_entities") or []
        brand = payload.get("brand") or payload.get("company")
        if not brand:
            raise KeyError("brand or company is required in LLM payload")
        if not key_entities:
            key_entities = [brand]
        category = payload.get("product_category") or payload.get("ticker")
        if isinstance(category, str) and category.strip().upper() in {"", "N/A", "NULL", "NONE"}:
            category = None
        return cls(
            company=brand,
            ticker=category,
            sentiment=payload["sentiment"],
            summary=cls._format_summary(payload),
            key_entities=key_entities,
            source_url=source_url,
            keyword=keyword,
        )

    @staticmethod
    def _format_summary(payload: dict) -> str:
        summary = payload["summary"]
        event_type = payload.get("event_type")
        if event_type and not summary.startswith("["):
            return f"[{event_type}] {summary}"
        return summary
