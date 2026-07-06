"""Central configuration loaded from environment variables."""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    openrouter_api_key: str = Field(default="", description="OpenRouter API key")
    openrouter_model: str = Field(
        default="openrouter/free",
        description="Model slug on OpenRouter (openrouter/free = auto free model)",
    )
    llm_provider: str = Field(
        default="openrouter",
        description="LLM provider: openrouter | gemini",
    )
    llm_api_key: str = Field(
        default="",
        description="Fallback API key (OPENROUTER_API_KEY preferred)",
    )
    llm_model: str = Field(
        default="",
        description="Override model; empty uses OPENROUTER_MODEL",
    )
    llm_max_retries: int = Field(default=3, ge=1, le=5)
    database_url: str = Field(
        default="postgresql://finresearch:finresearch@localhost:5432/finresearch",
        description="PostgreSQL connection string",
    )
    default_ticker: str = Field(default="AAPL", description="Default stock ticker (if used)")
    watch_keywords: str = Field(
        default="NVDA,AAPL,META,Google",
        description="Comma-separated companies/keywords to track (private cos OK)",
    )
    scrape_interval_hours: int = Field(default=6, ge=1, le=24)

    @property
    def watch_keyword_list(self) -> list[str]:
        return [k.strip() for k in self.watch_keywords.split(",") if k.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
