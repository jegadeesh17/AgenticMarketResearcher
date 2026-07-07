"""FastAPI service for retail competitive intelligence events."""

from __future__ import annotations

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from src.database import get_db_stats, get_news_items
from src.metrics import read_pipeline_metrics

app = FastAPI(
    title="Retail Competitive Intelligence API",
    description="Structured e-commerce competitive events from agentic news pipeline.",
    version="1.0.0",
)


class EventOut(BaseModel):
    brand: str
    product_category: str | None
    sentiment: str
    summary: str
    keyword: str | None
    source_url: str | None
    key_entities: list[str]


@app.get("/health")
def health() -> dict:
    stats = get_db_stats()
    metrics = read_pipeline_metrics()
    return {
        "status": "ok",
        "database": stats,
        "last_pipeline_run": metrics,
    }


@app.get("/metrics")
def metrics() -> dict:
    payload = read_pipeline_metrics()
    if not payload:
        return {"message": "No pipeline run recorded yet."}
    return payload


@app.get("/events", response_model=list[EventOut])
def events(brand: str | None = None, limit: int = 50) -> list[EventOut]:
    if limit < 1 or limit > 200:
        raise HTTPException(status_code=422, detail="limit must be between 1 and 200")

    items = get_news_items(limit=limit, keyword=brand)
    return [
        EventOut(
            brand=item.company,
            product_category=item.ticker,
            sentiment=item.sentiment,
            summary=item.summary,
            keyword=item.keyword,
            source_url=item.source_url,
            key_entities=item.key_entities,
        )
        for item in items
    ]
