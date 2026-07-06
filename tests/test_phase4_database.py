"""Phase 4 checkpoint — database storage."""

import pytest
from sqlalchemy import create_engine, select

from src.database import get_latest_news, init_db, save_news_items
from src.models import FinancialNews
from src.schemas import FinancialNewsItem


@pytest.fixture
def memory_engine():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    init_db(engine)
    return engine


@pytest.fixture
def sample_item() -> FinancialNewsItem:
    return FinancialNewsItem(
        company="SpaceX",
        ticker=None,
        sentiment="BULLISH",
        summary="SpaceX valuation rises on Starlink subscriber growth and launch revenue.",
        key_entities=["SpaceX", "Starlink"],
        source_url="https://finance.yahoo.com/news/spacex-test-1.html",
        keyword="SpaceX",
    )


class TestInitDb:
    def test_init_db_creates_financial_news_table(self, memory_engine):
        with memory_engine.connect() as conn:
            tables = conn.dialect.get_table_names(conn)
        assert "financial_news" in tables


class TestSaveNewsItems:
    def test_save_single_item(self, memory_engine, sample_item):
        saved, skipped = save_news_items([sample_item], engine=memory_engine)
        assert saved == 1
        assert skipped == 0

    def test_duplicate_source_url_skipped(self, memory_engine, sample_item):
        save_news_items([sample_item], engine=memory_engine)
        saved, skipped = save_news_items([sample_item], engine=memory_engine)
        assert saved == 0
        assert skipped == 1

    def test_save_without_source_url_skipped(self, memory_engine, sample_item):
        item = sample_item.model_copy(update={"source_url": None})
        saved, skipped = save_news_items([item], engine=memory_engine)
        assert saved == 0
        assert skipped == 1


class TestGetLatestNews:
    def test_read_back_saved_item(self, memory_engine, sample_item):
        save_news_items([sample_item], engine=memory_engine)
        rows = get_latest_news(engine=memory_engine)
        assert len(rows) == 1
        assert rows[0].company == "SpaceX"
        assert rows[0].sentiment == "BULLISH"

    def test_filter_by_keyword(self, memory_engine, sample_item):
        anthropic = sample_item.model_copy(
            update={
                "company": "Anthropic",
                "keyword": "Anthropic",
                "source_url": "https://finance.yahoo.com/news/anthropic-test.html",
            }
        )
        save_news_items([sample_item, anthropic], engine=memory_engine)
        rows = get_latest_news(keyword="Anthropic", engine=memory_engine)
        assert len(rows) == 1
        assert rows[0].company == "Anthropic"


class TestOrmRoundTrip:
    def test_key_entities_stored_as_json(self, memory_engine, sample_item):
        save_news_items([sample_item], engine=memory_engine)
        with memory_engine.connect() as conn:
            row = conn.execute(select(FinancialNews)).mappings().first()
        assert row is not None
        assert "Starlink" in row["key_entities"]
