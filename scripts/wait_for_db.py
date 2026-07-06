"""Block until PostgreSQL is ready (Docker Compose startup)."""

from __future__ import annotations

import os
import sys
import time

from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError


def wait_for_database(database_url: str, *, timeout: int = 90, interval: float = 2.0) -> bool:
    if not database_url or "postgresql" not in database_url:
        print("wait_for_db: not PostgreSQL — skipping")
        return True

    engine = create_engine(database_url, pool_pre_ping=True)
    deadline = time.time() + timeout
    attempt = 0

    while time.time() < deadline:
        attempt += 1
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            print(f"wait_for_db: PostgreSQL ready (attempt {attempt})")
            return True
        except OperationalError as exc:
            print(f"wait_for_db: waiting... ({exc.__class__.__name__})")
            time.sleep(interval)

    return False


def main() -> int:
    url = os.environ.get("DATABASE_URL", "")
    if not wait_for_database(url):
        print("wait_for_db: timeout — database not reachable", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
