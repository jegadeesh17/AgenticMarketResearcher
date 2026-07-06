"""SQLAlchemy ORM models."""

from __future__ import annotations

import json
from datetime import datetime

from sqlalchemy import DateTime, Integer, String, Text, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from src.schemas import FinancialNewsItem


class Base(DeclarativeBase):
    pass


class FinancialNews(Base):
    __tablename__ = "financial_news"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    company: Mapped[str] = mapped_column(String(255), nullable=False)
    ticker: Mapped[str | None] = mapped_column(String(32), nullable=True)
    sentiment: Mapped[str] = mapped_column(String(16), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    key_entities: Mapped[str] = mapped_column(Text, nullable=False)
    source_url: Mapped[str] = mapped_column(String(512), unique=True, nullable=False)
    keyword: Mapped[str | None] = mapped_column(String(64), nullable=True)
    scraped_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    parsed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    @classmethod
    def from_pydantic(cls, item: FinancialNewsItem) -> FinancialNews:
        if not item.source_url:
            raise ValueError("source_url is required to save a news item")
        return cls(
            company=item.company,
            ticker=item.ticker,
            sentiment=item.sentiment,
            summary=item.summary,
            key_entities=json.dumps(item.key_entities),
            source_url=item.source_url,
            keyword=item.keyword,
            scraped_at=None,
            parsed_at=item.parsed_at,
        )

    def to_pydantic(self) -> FinancialNewsItem:
        return FinancialNewsItem(
            company=self.company,
            ticker=self.ticker,
            sentiment=self.sentiment,  # type: ignore[arg-type]
            summary=self.summary,
            key_entities=json.loads(self.key_entities),
            source_url=self.source_url,
            keyword=self.keyword,
            parsed_at=self.parsed_at,
        )
