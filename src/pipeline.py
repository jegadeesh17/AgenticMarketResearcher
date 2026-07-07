"""
End-to-end pipeline: scrape → parse → save.

Called manually or by the scheduler (Phase 5).
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone

from src.ai_agent import parse_articles
from src.config import Settings, get_settings
from src.database import init_db, save_news_items
from src.scraper import scrape_keywords

logger = logging.getLogger(__name__)


@dataclass
class PipelineResult:
    started_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    keywords: list[str] = field(default_factory=list)
    scraped: int = 0
    parsed: int = 0
    saved: int = 0
    skipped_duplicates: int = 0
    parse_failures: int = 0
    errors: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "started_at": self.started_at.isoformat(),
            "keywords": self.keywords,
            "scraped": self.scraped,
            "parsed": self.parsed,
            "saved": self.saved,
            "skipped_duplicates": self.skipped_duplicates,
            "parse_failures": self.parse_failures,
            "errors": self.errors,
        }


def run_pipeline(
    *,
    limit_per_keyword: int = 3,
    settings: Settings | None = None,
) -> PipelineResult:
    """
    Run one full pipeline cycle.

    Default limit_per_keyword=3 to respect OpenRouter free tier (50 req/day).
    """
    settings = settings or get_settings()
    result = PipelineResult(keywords=settings.watch_keyword_list)

    init_db()
    logger.info("Pipeline started for keywords=%s", result.keywords)

    try:
        articles = scrape_keywords(result.keywords, limit_per_keyword=limit_per_keyword)
        result.scraped = len(articles)
        logger.info("Scraped %s articles", result.scraped)
    except Exception as exc:
        result.errors.append(f"scrape failed: {exc}")
        logger.exception("Scrape failed")
        return result

    if not articles:
        logger.warning("No articles scraped")
        return result

    parsed = parse_articles(articles, settings=settings)
    result.parsed = len(parsed)
    result.parse_failures = result.scraped - result.parsed
    logger.info("Parsed %s / %s articles", result.parsed, result.scraped)

    if not parsed:
        return result

    try:
        saved, skipped = save_news_items(parsed)
        result.saved = saved
        result.skipped_duplicates = skipped
        logger.info("Saved %s rows (%s duplicates skipped)", saved, skipped)
    except Exception as exc:
        result.errors.append(f"save failed: {exc}")
        logger.exception("Save failed")

    try:
        from src.metrics import record_pipeline_result

        record_pipeline_result(result)
    except Exception as exc:
        logger.warning("Failed to record pipeline metrics: %s", exc)

    return result
