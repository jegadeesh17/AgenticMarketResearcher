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
    keyword="SpaceX",
    title="SpaceX valuation reaches new high amid Starlink growth",
    url="https://finance.yahoo.com/news/spacex-valuation-test.html",
    raw_text=(
        "SpaceX is reportedly seeking a higher private market valuation as Starlink "
        "subscriber growth accelerates. Analysts said the launch business remains "
        "profitable while investors watch a potential IPO timeline. Competitors include "
        "Blue Origin and Rocket Lab."
    ),
)

VALID_LLM_JSON = """{
  "company": "SpaceX",
  "ticker": null,
  "sentiment": "BULLISH",
  "summary": "SpaceX is pursuing a higher valuation driven by Starlink growth and launch revenue.",
  "key_entities": ["SpaceX", "Starlink", "Blue Origin", "Rocket Lab"]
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
            "company": "Anthropic",
            "ticker": "N/A",
            "sentiment": "NEUTRAL",
            "summary": "Anthropic expands enterprise AI partnerships.",
            "key_entities": ["Anthropic", "Claude"],
        }
        item = FinancialNewsItem.from_llm_payload(
            payload, source_url="https://example.com", keyword="Anthropic"
        )
        assert item.ticker is None
        assert item.sentiment == "NEUTRAL"


class TestParseWithRetry:
    def test_parse_succeeds_on_valid_openrouter_json(self):
        with patch("src.ai_agent.httpx.post", return_value=_openrouter_response(VALID_LLM_JSON)):
            item = _parse_with_retry(SAMPLE_ARTICLE, settings=OPENROUTER_SETTINGS)

        assert item.company == "SpaceX"
        assert item.sentiment == "BULLISH"
        assert item.keyword == "SpaceX"

    def test_parse_retries_on_invalid_json(self):
        with patch(
            "src.ai_agent.httpx.post",
            side_effect=[
                _openrouter_response("not-json"),
                _openrouter_response(VALID_LLM_JSON),
            ],
        ):
            item = _parse_with_retry(SAMPLE_ARTICLE, settings=OPENROUTER_SETTINGS)

        assert item.company == "SpaceX"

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
            company="SpaceX",
            ticker=None,
            sentiment="BULLISH",
            summary="SpaceX valuation rises on Starlink momentum.",
            key_entities=["SpaceX", "Starlink"],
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
