"""Dashboard data helpers — testable without Streamlit."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from src.database import get_db_stats, get_news_items
from src.schemas import FinancialNewsItem


def items_to_dataframe(items: list[FinancialNewsItem]) -> pd.DataFrame:
    if not items:
        return pd.DataFrame(
            columns=[
                "company",
                "ticker",
                "sentiment",
                "summary",
                "keyword",
                "parsed_at",
                "source_url",
            ]
        )
    rows = [
        {
            "company": item.company,
            "ticker": item.ticker or "—",
            "sentiment": item.sentiment,
            "summary": item.summary,
            "keyword": item.keyword or "—",
            "parsed_at": item.parsed_at,
            "source_url": item.source_url or "",
        }
        for item in items
    ]
    df = pd.DataFrame(rows)
    if not df.empty:
        df["parsed_at"] = pd.to_datetime(df["parsed_at"])
    return df


def load_dashboard_data(
    *,
    keyword: str | None = None,
    ticker: str | None = None,
    limit: int = 100,
) -> tuple[pd.DataFrame, dict]:
    stats = get_db_stats()
    ticker_q = ticker.strip().upper() if ticker and ticker.strip() else None
    keyword_q = keyword.strip() if keyword and keyword.strip() else None
    items = get_news_items(limit=limit, keyword=keyword_q, ticker=ticker_q)
    return items_to_dataframe(items), stats


def build_sentiment_chart(df: pd.DataFrame) -> go.Figure:
    """Sentiment distribution — bar chart by keyword if available."""
    if df.empty:
        fig = go.Figure()
        fig.update_layout(title="No data yet — run the pipeline first")
        return fig

    if "keyword" in df.columns and df["keyword"].nunique() > 1:
        counts = df.groupby(["keyword", "sentiment"], as_index=False).size()
        counts.columns = ["keyword", "sentiment", "count"]
        fig = px.bar(
            counts,
            x="keyword",
            y="count",
            color="sentiment",
            barmode="group",
            title="Sentiment by Watch Keyword",
            color_discrete_map={
                "BULLISH": "#22c55e",
                "BEARISH": "#ef4444",
                "NEUTRAL": "#94a3b8",
            },
        )
    else:
        counts = df["sentiment"].value_counts().reset_index()
        counts.columns = ["sentiment", "count"]
        fig = px.bar(
            counts,
            x="sentiment",
            y="count",
            title="Sentiment Distribution",
            color="sentiment",
            color_discrete_map={
                "BULLISH": "#22c55e",
                "BEARISH": "#ef4444",
                "NEUTRAL": "#94a3b8",
            },
        )

    fig.update_layout(showlegend=True, xaxis_title="", yaxis_title="Articles")
    return fig


def truncate_summary(text: str, max_len: int = 160) -> str:
    if len(text) <= max_len:
        return text
    return text[: max_len - 3] + "..."
