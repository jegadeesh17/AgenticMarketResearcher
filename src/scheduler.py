"""
APScheduler job — run the market research pipeline on an interval.

Usage:
    python -m src.scheduler          # run on interval (blocks)
    python -m src.scheduler --once   # single cycle then exit
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.interval import IntervalTrigger

from src.config import get_settings
from src.database import get_db_stats
from src.pipeline import run_pipeline

LOG_DIR = Path("logs")
LOG_FILE = LOG_DIR / "pipeline.log"


def _configure_logging() -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.FileHandler(LOG_FILE, encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ],
    )


def _job(limit_per_keyword: int = 3) -> None:
    result = run_pipeline(limit_per_keyword=limit_per_keyword)
    stats = get_db_stats()
    logging.getLogger(__name__).info(
        "Pipeline done: %s | DB total rows: %s",
        result.to_dict(),
        stats["total_rows"],
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Agentic Market Researcher scheduler")
    parser.add_argument(
        "--once",
        action="store_true",
        help="Run pipeline once and exit (good for testing)",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=3,
        help="Articles per keyword per run (default 3 for free API tier)",
    )
    args = parser.parse_args()

    _configure_logging()
    settings = get_settings()

    if args.once:
        _job(limit_per_keyword=args.limit)
        return

    scheduler = BlockingScheduler()
    scheduler.add_job(
        _job,
        trigger=IntervalTrigger(hours=settings.scrape_interval_hours),
        kwargs={"limit_per_keyword": args.limit},
        id="market_research_pipeline",
        replace_existing=True,
    )
    logging.getLogger(__name__).info(
        "Scheduler started — every %s hours (limit %s/keyword)",
        settings.scrape_interval_hours,
        args.limit,
    )
    _job(limit_per_keyword=args.limit)  # run immediately on start
    scheduler.start()


if __name__ == "__main__":
    main()
