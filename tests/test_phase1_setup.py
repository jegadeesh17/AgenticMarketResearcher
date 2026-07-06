"""
Phase 1 checkpoint tests — Project Setup & MLOps Foundation.

Run: pytest tests/test_phase1_setup.py -v
"""

import importlib
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC = PROJECT_ROOT / "src"


@pytest.fixture(scope="module")
def project_root() -> Path:
    return PROJECT_ROOT


class TestProjectStructure:
    """Verify scaffold and key files exist."""

    @pytest.mark.parametrize(
        "relative_path",
        [
            "src/config.py",
            "app/app.py",
            "requirements.txt",
            "docker-compose.yml",
            ".env.example",
            "README.md",
            "notebooks/AgenticMarketResearcher.ipynb",
        ],
    )
    def test_required_files_exist(self, project_root: Path, relative_path: str):
        path = project_root / relative_path
        assert path.exists(), f"Missing required file: {relative_path}"


class TestDependenciesImportable:
    """Verify pinned packages can be imported (after pip install)."""

    @pytest.mark.parametrize(
        "module_name",
        [
            "dotenv",
            "pydantic",
            "pydantic_settings",
            "playwright",
            "httpx",
            "sqlalchemy",
            "psycopg2",
            "apscheduler",
            "streamlit",
            "plotly",
            "pandas",
            "pytest",
        ],
    )
    def test_package_importable(self, module_name: str):
        importlib.import_module(module_name)


class TestConfig:
    """Verify settings module loads and has expected fields."""

    def test_settings_loads_with_defaults(self):
        sys.path.insert(0, str(SRC.parent))
        if "src.config" in sys.modules:
            importlib.reload(sys.modules["src.config"])
        from src.config import Settings

        settings = Settings()
        assert settings.default_ticker == "AAPL"
        assert settings.watch_keyword_list == ["NVDA", "AAPL", "META", "Google"]
        assert settings.scrape_interval_hours == 6
        assert settings.database_url  # sqlite (dev) or postgresql (docker)


class TestPlaywrightBrowsers:
    """Verify Playwright Chromium is installed."""

    def test_chromium_installed(self):
        result = subprocess.run(
            [sys.executable, "-m", "playwright", "install", "--dry-run", "chromium"],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, (
            "Playwright Chromium not installed. Run: python -m playwright install chromium"
        )


class TestDatabaseCheckpoint:
    """Verify DATABASE_URL from .env is reachable (SQLite or PostgreSQL)."""

    def test_database_connection(self):
        from sqlalchemy import create_engine, text
        from src.config import Settings

        settings = Settings()
        connect_args = {}
        if settings.database_url.startswith("sqlite"):
            connect_args["check_same_thread"] = False

        engine = create_engine(settings.database_url, connect_args=connect_args)
        with engine.connect() as conn:
            row = conn.execute(text("SELECT 1")).scalar()
            assert row == 1


def _docker_exe() -> str | None:
    found = shutil.which("docker")
    if found:
        return found
    win_path = Path(r"C:\Program Files\Docker\Docker\resources\bin\docker.exe")
    return str(win_path) if win_path.exists() else None


def _docker_engine_running() -> bool:
    docker = _docker_exe()
    if not docker:
        return False
    try:
        result = subprocess.run(
            [docker, "info"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        return result.returncode == 0
    except (subprocess.TimeoutExpired, OSError):
        return False


class TestDockerPostgres:
    """Optional — PostgreSQL via Docker (skipped if virtualization/Docker unavailable)."""

    def test_docker_available(self):
        if not _docker_exe():
            pytest.skip("Docker not installed")
        if not _docker_engine_running():
            pytest.skip(
                "Docker engine not running — enable virtualization (SVM) in BIOS, "
                "or use SQLite: DATABASE_URL=sqlite:///data/finresearch.db"
            )

    def test_postgres_container_healthy(self):
        if not _docker_engine_running():
            pytest.skip("Docker engine not running")

        docker = _docker_exe()
        result = subprocess.run(
            [docker, "compose", "ps", "--status", "running", "db"],
            capture_output=True,
            text=True,
            cwd=PROJECT_ROOT,
            timeout=15,
        )
        if result.returncode != 0 or "db" not in result.stdout:
            pytest.skip(
                "PostgreSQL container not running. Start with: docker compose up -d db"
            )

    def test_postgres_connection(self):
        if not _docker_engine_running():
            pytest.skip("Docker engine not running")

        from src.config import Settings

        settings = Settings()
        if not settings.database_url.startswith("postgresql"):
            pytest.skip("DATABASE_URL is not PostgreSQL — using SQLite dev mode")

        from sqlalchemy import create_engine, text

        engine = create_engine(settings.database_url)
        try:
            with engine.connect() as conn:
                row = conn.execute(text("SELECT 1")).scalar()
                assert row == 1
        except Exception as exc:
            pytest.skip(f"Cannot connect to PostgreSQL: {exc}")
