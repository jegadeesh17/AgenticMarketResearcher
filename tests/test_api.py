"""FastAPI endpoint tests."""

from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from src.schemas import FinancialNewsItem


@pytest.fixture
def client():
    sample = FinancialNewsItem(
        company="Flipkart",
        ticker="Fashion",
        sentiment="BULLISH",
        summary="[LAUNCH] Flipkart expands quick commerce footprint in tier-2 cities.",
        key_entities=["Flipkart", "Quick Commerce"],
        source_url="https://example.com/flipkart",
        keyword="Flipkart",
    )
    with patch("api.main.get_news_items", return_value=[sample]):
        with patch(
            "api.main.get_db_stats",
            return_value={"total_rows": 1, "by_keyword": {"Flipkart": 1}, "by_sentiment": {"BULLISH": 1}},
        ):
            with patch("api.main.read_pipeline_metrics", return_value={"parsed": 1, "scraped": 1}):
                from api.main import app

                yield TestClient(app)


class TestHealth:
    def test_health_returns_200(self, client):
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "ok"


class TestEvents:
    def test_events_returns_list(self, client):
        response = client.get("/events?brand=Flipkart")
        assert response.status_code == 200
        body = response.json()
        assert body[0]["brand"] == "Flipkart"
        assert body[0]["product_category"] == "Fashion"

    def test_events_invalid_limit(self, client):
        response = client.get("/events?limit=0")
        assert response.status_code == 422
