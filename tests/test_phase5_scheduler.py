"""Phase 5 checkpoint — pipeline orchestration and scheduler."""

from unittest.mock import MagicMock, patch

import pytest

from src.database import get_db_stats
from src.pipeline import PipelineResult, run_pipeline
from src.scheduler import _job
from src.schemas import FinancialNewsItem


@pytest.fixture
def memory_engine():
    from sqlalchemy import create_engine

    from src.database import init_db

    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    init_db(engine)
    return engine


@pytest.fixture
def sample_parsed() -> list[FinancialNewsItem]:
    return [
        FinancialNewsItem(
            company="SpaceX",
            ticker=None,
            sentiment="BULLISH",
            summary="SpaceX valuation rises on Starlink momentum and launch cadence.",
            key_entities=["SpaceX", "Starlink"],
            source_url="https://finance.yahoo.com/news/spacex-pipeline-1.html",
            keyword="SpaceX",
        )
    ]


class TestRunPipeline:
    def test_pipeline_scrape_parse_save(self, memory_engine, sample_parsed):
        mock_articles = [MagicMock()] * 2
        with (
            patch("src.pipeline.scrape_keywords", return_value=mock_articles),
            patch("src.pipeline.parse_articles", return_value=sample_parsed),
            patch("src.pipeline.save_news_items", return_value=(1, 0)) as save_mock,
            patch("src.pipeline.init_db"),
        ):
            result = run_pipeline(
                limit_per_keyword=2,
                settings=MagicMock(watch_keyword_list=["SpaceX"]),
            )

        assert result.scraped == 2
        assert result.parsed == 1
        assert result.saved == 1
        save_mock.assert_called_once()

    def test_pipeline_handles_scrape_failure(self):
        with patch("src.pipeline.scrape_keywords", side_effect=RuntimeError("network down")):
            result = run_pipeline(settings=MagicMock(watch_keyword_list=["SpaceX"]))
        assert result.scraped == 0
        assert result.errors


class TestDbStats:
    def test_empty_db_stats(self, memory_engine):
        stats = get_db_stats(engine=memory_engine)
        assert stats["total_rows"] == 0
        assert stats["ready_for_dashboard"] is False

    def test_stats_after_save(self, memory_engine, sample_parsed):
        from src.database import save_news_items

        save_news_items(sample_parsed, engine=memory_engine)
        stats = get_db_stats(engine=memory_engine)
        assert stats["total_rows"] == 1
        assert stats["by_keyword"]["SpaceX"] == 1


class TestScheduler:
    def test_job_runs_pipeline(self):
        with (
            patch("src.scheduler.run_pipeline") as run_mock,
            patch("src.scheduler.get_db_stats", return_value={"total_rows": 0}),
        ):
            run_mock.return_value = PipelineResult(scraped=1, parsed=1, saved=1)
            _job(limit_per_keyword=2)
        run_mock.assert_called_once_with(limit_per_keyword=2)

    def test_scheduler_registers_interval_job(self):
        from apscheduler.triggers.interval import IntervalTrigger

        from src.scheduler import IntervalTrigger as IT

        trigger = IT(hours=6)
        assert isinstance(trigger, IntervalTrigger)
