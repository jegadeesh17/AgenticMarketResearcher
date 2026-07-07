"""Phase 2 checkpoint — Playwright scraper."""

from unittest.mock import MagicMock, patch

import pytest

from src.scraper import (
    MIN_BODY_LEN,
    MIN_TITLE_LEN,
    _clean_body,
    _normalize_url,
    discover_article_links,
    scrape_keyword,
)
from src.schemas import RawArticle


class TestScraperHelpers:
    def test_normalize_url_strips_query(self):
        url = _normalize_url(
            "https://finance.yahoo.com/news/foo.html?guccounter=1"
        )
        assert url == "https://finance.yahoo.com/news/foo.html"

    def test_normalize_url_rejects_non_finance_when_finance_only(self):
        assert _normalize_url("https://example.com/news", finance_only=True) is None

    def test_normalize_url_allows_general_news_when_not_finance_only(self):
        assert _normalize_url("https://example.com/news", finance_only=False) == "https://example.com/news"

    def test_clean_body_removes_yahoo_noise(self):
        dirty = "Great article text. Oops, something went wrong Tip: Try a valid symbol"
        assert "Oops" not in _clean_body(dirty)


class TestDiscoverArticleLinks:
    def test_discover_returns_tuples_from_page(self):
        page = MagicMock()
        a1, a2 = MagicMock(), MagicMock()
        a1.get_attribute.return_value = "https://finance.yahoo.com/news/a.html"
        a1.inner_text.return_value = "Anthropic raises new funding round for AI"
        a2.get_attribute.return_value = "https://finance.yahoo.com/news/b.html"
        a2.inner_text.return_value = "SpaceX valuation hits record high in private markets"
        page.locator.return_value.all.return_value = [a1, a2]

        links = discover_article_links(page, "Anthropic", limit=10)
        assert len(links) == 2
        assert links[0][1].startswith("Anthropic")


class TestRawArticleSchema:
    def test_raw_article_validates(self):
        article = RawArticle(
            keyword="SpaceX",
            title="SpaceX IPO speculation grows",
            url="https://finance.yahoo.com/news/spacex.html",
            raw_text="x" * MIN_BODY_LEN,
        )
        assert article.keyword == "SpaceX"


@pytest.mark.integration
class TestLiveScraper:
    """Live network scrape — run with: pytest -m integration"""

    def test_scrape_keyword_returns_articles(self):
        articles = scrape_keyword("SpaceX", limit=3)
        assert len(articles) >= 1
        assert all(isinstance(a, RawArticle) for a in articles)
        assert all(len(a.raw_text) >= MIN_BODY_LEN for a in articles)
        assert all(len(a.title) >= MIN_TITLE_LEN for a in articles)

    def test_scrape_anthropic_keyword(self):
        articles = scrape_keyword("Anthropic", limit=3)
        assert len(articles) >= 1
