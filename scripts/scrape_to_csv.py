"""
Manual bulk scraper — saves raw articles to CSV (no LLM, no DB).

Use this to grow your dataset before running the parse pipeline.
Does not consume OpenRouter quota.

Examples:
  python scripts/scrape_to_csv.py
  python scripts/scrape_to_csv.py --limit 10 --output data/scraped_raw.csv
  python scripts/scrape_to_csv.py --keywords NVDA,AAPL --limit 5
"""

from __future__ import annotations

import argparse
import csv
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.config import get_settings
from src.scraper import scrape_keywords
from src.schemas import RawArticle

CSV_COLUMNS = ["keyword", "title", "url", "raw_text", "scraped_at", "char_count"]


def articles_to_rows(articles: list[RawArticle]) -> list[dict[str, str | int]]:
    return [
        {
            "keyword": article.keyword,
            "title": article.title,
            "url": str(article.url),
            "raw_text": article.raw_text,
            "scraped_at": article.scraped_at.isoformat(),
            "char_count": len(article.raw_text),
        }
        for article in articles
    ]


def load_existing_urls(path: Path) -> set[str]:
    if not path.exists():
        return set()
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        return {row["url"] for row in reader if row.get("url")}


def write_csv(
    path: Path,
    rows: list[dict[str, str | int]],
    *,
    append: bool,
) -> tuple[int, int]:
    """Write rows to CSV. Returns (written, skipped_duplicates)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    existing_urls = load_existing_urls(path) if append else set()

    new_rows: list[dict[str, str | int]] = []
    skipped = 0
    for row in rows:
        url = str(row["url"])
        if url in existing_urls:
            skipped += 1
            continue
        new_rows.append(row)
        existing_urls.add(url)

    mode = "a" if append and path.exists() else "w"
    with path.open(mode, newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_COLUMNS)
        if mode == "w":
            writer.writeheader()
        writer.writerows(new_rows)

    return len(new_rows), skipped


def parse_args() -> argparse.Namespace:
    settings = get_settings()
    parser = argparse.ArgumentParser(
        description="Scrape Yahoo Finance news to CSV (raw text, no LLM)."
    )
    parser.add_argument(
        "--keywords",
        default=",".join(settings.watch_keyword_list),
        help="Comma-separated keywords/tickers (default: WATCH_KEYWORDS from .env)",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=10,
        help="Max articles per keyword (default: 10)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "data" / "scraped_raw.csv",
        help="Output CSV path (default: data/scraped_raw.csv)",
    )
    parser.add_argument(
        "--append",
        action="store_true",
        help="Append to existing CSV; skip duplicate URLs",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    keywords = [k.strip() for k in args.keywords.split(",") if k.strip()]
    if not keywords:
        print("Error: no keywords provided.", file=sys.stderr)
        return 1

    print(f"Scraping {len(keywords)} keywords, limit={args.limit} each...")
    print(f"Keywords: {keywords}")

    articles = scrape_keywords(keywords, limit_per_keyword=args.limit)
    rows = articles_to_rows(articles)
    written, skipped = write_csv(args.output, rows, append=args.append)

    total_chars = sum(int(r["char_count"]) for r in rows)
    print()
    print("Scrape complete")
    print(f"  Articles fetched:  {len(articles)}")
    print(f"  Rows written:      {written}")
    print(f"  Duplicates skipped:{skipped}")
    print(f"  Total raw chars:   {total_chars:,}")
    print(f"  Output file:       {args.output.resolve()}")
    print(f"  File size:         {args.output.stat().st_size / 1024:.1f} KB")
    print()
    print("Next steps:")
    print("  1. Clean with rules in docs/DATA_CLEANING_RULES.md")
    print("  2. Parse cleaned rows via notebook Step 4 or src/pipeline.py")

    return 0 if written > 0 or len(articles) == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
