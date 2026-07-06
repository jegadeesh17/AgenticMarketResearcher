"""Database engine, sessions, and persistence helpers."""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path

from sqlalchemy import create_engine, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from src.config import Settings, get_settings
from src.models import Base, FinancialNews
from src.schemas import FinancialNewsItem


def get_engine(settings: Settings | None = None) -> Engine:
    settings = settings or get_settings()
    connect_args: dict = {}
    if settings.database_url.startswith("sqlite"):
        connect_args["check_same_thread"] = False
        db_path = settings.database_url.replace("sqlite:///", "")
        if db_path and db_path != ":memory:":
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    return create_engine(settings.database_url, connect_args=connect_args)


def init_db(engine: Engine | None = None) -> None:
    """Create tables if they do not exist."""
    engine = engine or get_engine()
    Base.metadata.create_all(engine)


@contextmanager
def get_session(engine: Engine | None = None):
    engine = engine or get_engine()
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session: Session = session_factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def save_news_items(
    items: list[FinancialNewsItem],
    *,
    engine: Engine | None = None,
) -> tuple[int, int]:
    """
    Persist news items. Skips duplicates by source_url.

    Returns:
        (saved_count, skipped_count)
    """
    if not items:
        return 0, 0

    saved = 0
    skipped = 0
    with get_session(engine) as session:
        for item in items:
            if not item.source_url:
                skipped += 1
                continue
            exists = session.scalar(
                select(FinancialNews.id).where(FinancialNews.source_url == item.source_url)
            )
            if exists:
                skipped += 1
                continue
            session.add(FinancialNews.from_pydantic(item))
            saved += 1
    return saved, skipped


def get_db_stats(*, engine: Engine | None = None) -> dict:
    """Summary counts for dashboard / health checks."""
    from sqlalchemy import text

    engine = engine or get_engine()
    init_db(engine)

    with engine.connect() as conn:
        total = conn.execute(text("SELECT COUNT(*) FROM financial_news")).scalar() or 0
        by_keyword = dict(
            conn.execute(
                text(
                    "SELECT keyword, COUNT(*) FROM financial_news "
                    "GROUP BY keyword ORDER BY COUNT(*) DESC"
                )
            ).fetchall()
        )
        by_sentiment = dict(
            conn.execute(
                text(
                    "SELECT sentiment, COUNT(*) FROM financial_news "
                    "GROUP BY sentiment ORDER BY COUNT(*) DESC"
                )
            ).fetchall()
        )
        latest = conn.execute(
            text("SELECT MAX(parsed_at) FROM financial_news")
        ).scalar()

    return {
        "total_rows": total,
        "by_keyword": by_keyword,
        "by_sentiment": by_sentiment,
        "latest_parsed_at": latest,
        "ready_for_dashboard": total >= 5,
    }


def get_latest_news(
    limit: int = 50,
    *,
    keyword: str | None = None,
    engine: Engine | None = None,
) -> list[FinancialNewsItem]:
    """Read recent news rows, optionally filtered by keyword."""
    return get_news_items(limit=limit, keyword=keyword, engine=engine)


def get_news_items(
    limit: int = 100,
    *,
    keyword: str | None = None,
    ticker: str | None = None,
    engine: Engine | None = None,
) -> list[FinancialNewsItem]:
    """Read news rows with optional keyword and ticker filters."""
    with get_session(engine) as session:
        stmt = select(FinancialNews).order_by(FinancialNews.parsed_at.desc()).limit(limit)
        if keyword:
            stmt = stmt.where(FinancialNews.keyword == keyword)
        if ticker:
            stmt = stmt.where(FinancialNews.ticker.ilike(ticker))
        rows = session.scalars(stmt).all()
        return [row.to_pydantic() for row in rows]
