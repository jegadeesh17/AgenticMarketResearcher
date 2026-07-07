"""Pipeline metrics persistence for health checks and API."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from src.pipeline import PipelineResult

PROJECT_ROOT = Path(__file__).resolve().parents[1]
METRICS_PATH = PROJECT_ROOT / "logs" / "pipeline_metrics.json"


def record_pipeline_result(result: PipelineResult) -> dict:
    """Persist the latest pipeline run metrics to logs/pipeline_metrics.json."""
    payload = {
        "recorded_at": datetime.now(timezone.utc).isoformat(),
        **result.to_dict(),
        "parse_success_rate": (
            round(result.parsed / result.scraped, 4) if result.scraped else 0.0
        ),
    }
    METRICS_PATH.parent.mkdir(parents=True, exist_ok=True)
    METRICS_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload


def read_pipeline_metrics() -> dict:
    if not METRICS_PATH.exists():
        return {}
    try:
        return json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {}
