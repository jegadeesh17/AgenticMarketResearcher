"""E-commerce Competitive Intelligence Dashboard."""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

# Project root on path (streamlit run from repo root)
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.config import get_settings
from src.dashboard import build_sentiment_chart, load_dashboard_data, truncate_summary

st.set_page_config(
    page_title="Retail Competitive Intelligence",
    page_icon="🛒",
    layout="wide",
)

settings = get_settings()


@st.cache_data(ttl=60)
def _cached_load(keyword: str | None, ticker: str | None):
    return load_dashboard_data(keyword=keyword, ticker=ticker)


def main() -> None:
    st.title("E-commerce Competitive Intelligence")
    st.caption("Retail news → LLM structured events → database → API")

    with st.sidebar:
        st.header("Filters")
        keyword_filter = st.selectbox(
            "Brand keyword",
            options=["All"] + settings.watch_keyword_list,
            index=0,
        )
        category_filter = st.text_input("Product category (optional)", placeholder="e.g. Fashion")
        if st.button("Refresh data", type="primary"):
            _cached_load.clear()
            st.rerun()

        st.divider()
        st.markdown("**Watch list**")
        for kw in settings.watch_keyword_list:
            st.markdown(f"- `{kw}`")

    kw = None if keyword_filter == "All" else keyword_filter
    df, stats = _cached_load(kw, category_filter or None)

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total events", stats["total_rows"])
    col2.metric("Bullish", stats["by_sentiment"].get("BULLISH", 0))
    col3.metric("Bearish", stats["by_sentiment"].get("BEARISH", 0))
    col4.metric("Neutral", stats["by_sentiment"].get("NEUTRAL", 0))

    latest = stats.get("latest_parsed_at")
    if latest:
        st.caption(f"Last updated: {latest}")

    st.subheader("Competitive sentiment overview")
    st.plotly_chart(build_sentiment_chart(df), use_container_width=True)

    st.subheader("Latest competitive events")
    if df.empty:
        st.info(
            "No rows match your filters. Run the pipeline:\n\n"
            "`python -m src.scheduler --once --limit 1`"
        )
        return

    display = df.copy()
    display = display.rename(columns={"company": "brand", "ticker": "product_category"})
    display["summary"] = display["summary"].apply(truncate_summary)
    display["parsed_at"] = display["parsed_at"].dt.strftime("%Y-%m-%d %H:%M")
    display = display[
        ["brand", "product_category", "sentiment", "keyword", "summary", "parsed_at", "source_url"]
    ]
    st.dataframe(
        display,
        use_container_width=True,
        hide_index=True,
        column_config={
            "source_url": st.column_config.LinkColumn("Source"),
            "sentiment": st.column_config.TextColumn("Sentiment"),
        },
    )


main()
