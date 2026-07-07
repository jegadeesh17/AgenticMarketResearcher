"""Phase 3 checkpoint — LLM parsing agent."""

from unittest.mock import MagicMock, patch

import httpx
import pytest

from src.ai_agent import (
    _extract_json_text,
    _parse_with_retry,
    parse_article,
    parse_articles,
)
from src.config import get_settings
from src.schemas import FinancialNewsItem, RawArticle

SAMPLE_ARTICLE = RawArticle(
    keyword="Flipkart",
    title="Flipkart expands quick commerce in tier-2 cities",
    url="https://finance.yahoo.com/news/flipkart-expansion-test.html",
    raw_text=(
        "Flipkart is expanding its quick commerce operations across tier-2 cities in India "
        "as competition intensifies with Amazon India and Zepto. Analysts said the move "
        "targets faster grocery and fashion deliveries for value-conscious shoppers."
    ),
)

VALID_LLM_JSON = """{
  "brand": "Flipkart",
  "product_category": "Quick Commerce",
  "event_type": "EXPANSION",
  "sentiment": "BULLISH",
  "summary": "Flipkart expands quick commerce delivery in tier-2 Indian cities.",
  "key_entities": ["Flipkart", "Quick Commerce", "Amazon India"]
}"""

OPENROUTER_SETTINGS = MagicMock(
    llm_provider="openrouter",
    openrouter_api_key="sk-or-test",
    llm_api_key="",
    llm_model="meta-llama/llama-3.3-70b-instruct:free",
    openrouter_model="meta-llama/llama-3.3-70b-instruct:free",
    llm_max_retries=3,
)


def _openrouter_response(content: str) -> MagicMock:
    mock = MagicMock()
    mock.raise_for_status = MagicMock()
    mock.json.return_value = {
        "choices": [{"message": {"content": content}}]
    }
    return mock


class TestJsonHelpers:
    def test_extract_json_strips_markdown_fence(self):
        wrapped = "```json\n" + VALID_LLM_JSON + "\n```"
        assert _extract_json_text(wrapped).startswith("{")


class TestFinancialNewsItemSchema:
    def test_from_llm_payload_normalizes_empty_ticker(self):
        payload = {
            "brand": "Myntra",
            "product_category": "Fashion",
            "event_type": "LAUNCH",
            "sentiment": "NEUTRAL",
            "summary": "Myntra launches a new festive fashion collection.",
            "key_entities": ["Myntra", "Fashion"],
        }
        item = FinancialNewsItem.from_llm_payload(
            payload, source_url="https://example.com", keyword="Myntra"
        )
        assert item.company == "Myntra"
        assert item.ticker == "Fashion"
        assert item.sentiment == "NEUTRAL"


class TestParseWithRetry:
    def test_parse_succeeds_on_valid_openrouter_json(self):
        with patch("src.ai_agent.httpx.post", return_value=_openrouter_response(VALID_LLM_JSON)):
            item = _parse_with_retry(SAMPLE_ARTICLE, settings=OPENROUTER_SETTINGS)

        assert item.company == "Flipkart"
        assert item.sentiment == "BULLISH"
        assert item.keyword == "Flipkart"
        assert item.summary.startswith("[EXPANSION]")

    def test_parse_retries_on_invalid_json(self):
        with patch(
            "src.ai_agent.httpx.post",
            side_effect=[
                _openrouter_response("not-json"),
                _openrouter_response(VALID_LLM_JSON),
            ],
        ):
            item = _parse_with_retry(SAMPLE_ARTICLE, settings=OPENROUTER_SETTINGS)

        assert item.company == "Flipkart"

    def test_parse_raises_after_max_retries(self):
        settings = MagicMock(
            llm_provider="openrouter",
            openrouter_api_key="sk-or-test",
            llm_api_key="",
            llm_model="meta-llama/llama-3.3-70b-instruct:free",
            openrouter_model="meta-llama/llama-3.3-70b-instruct:free",
            llm_max_retries=2,
        )
        with patch("src.ai_agent.httpx.post", return_value=_openrouter_response("{}")):
            with pytest.raises(RuntimeError):
                _parse_with_retry(SAMPLE_ARTICLE, settings=settings)


class TestParseArticlesBatch:
    def test_batch_skips_failed_articles(self):
        good_item = FinancialNewsItem(
            company="Flipkart",
            ticker="Quick Commerce",
            sentiment="BULLISH",
            summary="[EXPANSION] Flipkart expands quick commerce in tier-2 cities.",
            key_entities=["Flipkart", "Amazon India"],
        )
        with patch("src.ai_agent.parse_article", side_effect=[good_item, RuntimeError("fail")]):
            results = parse_articles([SAMPLE_ARTICLE, SAMPLE_ARTICLE])
        assert len(results) == 1


@pytest.mark.integration
class TestLiveOpenRouterParser:
    def test_parse_article_live(self):
        settings = get_settings()
        if not settings.openrouter_api_key:
            pytest.skip("OPENROUTER_API_KEY not set in .env")

        try:
            item = parse_article(SAMPLE_ARTICLE)
        except RuntimeError as exc:
            cause = str(exc.__cause__ or exc)
            if "429" in cause or "401" in cause:
                pytest.skip(f"OpenRouter quota/auth issue: {cause[:120]}")
            raise

        assert item.company
        assert item.sentiment in {"BULLISH", "BEARISH", "NEUTRAL"}
        assert len(item.summary) >= 10
        assert len(item.key_entities) >= 1
