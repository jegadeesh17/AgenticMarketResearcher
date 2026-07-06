"""Phase 7 checkpoint — Docker containerization."""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def _docker_available() -> bool:
    return shutil.which("docker") is not None


class TestDockerFilesExist:
    @pytest.mark.parametrize(
        "relative_path",
        [
            "Dockerfile",
            ".dockerignore",
            "docker-compose.yml",
            "scripts/docker-entrypoint.sh",
            "scripts/wait_for_db.py",
        ],
    )
    def test_required_files_exist(self, relative_path: str):
        assert (PROJECT_ROOT / relative_path).exists(), f"Missing {relative_path}"


class TestDockerfileContent:
    @pytest.fixture
    def dockerfile(self) -> str:
        return (PROJECT_ROOT / "Dockerfile").read_text(encoding="utf-8")

    def test_uses_playwright_base_image(self, dockerfile: str):
        assert "playwright" in dockerfile.lower()

    def test_installs_requirements(self, dockerfile: str):
        assert "requirements.txt" in dockerfile

    def test_exposes_streamlit_port(self, dockerfile: str):
        assert "8501" in dockerfile

    def test_has_entrypoint(self, dockerfile: str):
        assert "docker-entrypoint.sh" in dockerfile


class TestDockerComposeContent:
    @pytest.fixture
    def compose(self) -> str:
        return (PROJECT_ROOT / "docker-compose.yml").read_text(encoding="utf-8")

    def test_defines_db_service(self, compose: str):
        assert re.search(r"^\s*db:\s*$", compose, re.MULTILINE)

    def test_defines_pipeline_service(self, compose: str):
        assert re.search(r"^\s*pipeline:\s*$", compose, re.MULTILINE)

    def test_defines_dashboard_service(self, compose: str):
        assert re.search(r"^\s*dashboard:\s*$", compose, re.MULTILINE)

    def test_dashboard_port_mapping(self, compose: str):
        assert "8501:8501" in compose

    def test_pipeline_uses_postgres_url(self, compose: str):
        assert "postgresql://finresearch:finresearch@db:5432/finresearch" in compose

    def test_db_healthcheck(self, compose: str):
        assert "pg_isready" in compose


class TestWaitForDb:
    def test_skips_non_postgres_url(self):
        from scripts.wait_for_db import wait_for_database

        assert wait_for_database("sqlite:///data/finresearch.db") is True


@pytest.mark.integration
class TestDockerComposeIntegration:
    @pytest.fixture(autouse=True)
    def _require_docker(self):
        if not _docker_available():
            pytest.skip("Docker not installed or not on PATH")

    def test_compose_config_valid(self):
        result = subprocess.run(
            ["docker", "compose", "config"],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert result.returncode == 0, result.stderr
        assert "agentic-market-researcher" in result.stdout
        assert "dashboard" in result.stdout
        assert "pipeline" in result.stdout
