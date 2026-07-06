"""Phase 6 checkpoint — Streamlit dashboard helpers."""

import pandas as pd
import plotly.graph_objects as go

from src.dashboard import (
    build_sentiment_chart,
    items_to_dataframe,
    load_dashboard_data,
    truncate_summary,
)
from src.schemas import FinancialNewsItem


def _sample_items() -> list[FinancialNewsItem]:
    return [
        FinancialNewsItem(
            company="NVIDIA",
            ticker="NVDA",
            sentiment="BULLISH",
            summary="NVIDIA AI demand remains strong across data center customers.",
            key_entities=["NVIDIA", "AI"],
            keyword="NVDA",
            source_url="https://finance.yahoo.com/news/nvda-1.html",
        ),
        FinancialNewsItem(
            company="Apple Inc.",
            ticker="AAPL",
            sentiment="NEUTRAL",
            summary="Apple supply chain stable ahead of next product cycle.",
            key_entities=["Apple"],
            keyword="AAPL",
            source_url="https://finance.yahoo.com/news/aapl-1.html",
        ),
        FinancialNewsItem(
            company="Meta Platforms",
            ticker="META",
            sentiment="BEARISH",
            summary="Meta faces regulatory headwinds in EU ad markets.",
            key_entities=["Meta"],
            keyword="META",
            source_url="https://finance.yahoo.com/news/meta-1.html",
        ),
    ]


class TestItemsToDataframe:
    def test_empty_list(self):
        df = items_to_dataframe([])
        assert df.empty
        assert "company" in df.columns

    def test_maps_fields(self):
        df = items_to_dataframe(_sample_items())
        assert len(df) == 3
        assert set(df["sentiment"]) == {"BULLISH", "BEARISH", "NEUTRAL"}


class TestSentimentChart:
    def test_empty_df_returns_figure(self):
        fig = build_sentiment_chart(pd.DataFrame())
        assert isinstance(fig, go.Figure)

    def test_chart_with_data(self):
        df = items_to_dataframe(_sample_items())
        fig = build_sentiment_chart(df)
        assert isinstance(fig, go.Figure)
        assert fig.layout.title.text


class TestTruncateSummary:
    def test_short_text_unchanged(self):
        assert truncate_summary("hello") == "hello"

    def test_long_text_truncated(self):
        text = "x" * 200
        assert len(truncate_summary(text)) == 160
        assert truncate_summary(text).endswith("...")


class TestDashboardApp:
    def test_app_module_imports(self):
        import app.app  # noqa: F401

    def test_load_dashboard_data_from_db(self):
        df, stats = load_dashboard_data()
        assert isinstance(df, pd.DataFrame)
        assert "total_rows" in stats
