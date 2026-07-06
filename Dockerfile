# Playwright base image — Chromium + system deps pre-installed
FROM mcr.microsoft.com/playwright/python:v1.49.1-jammy

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ ./src/
COPY app/ ./app/
COPY scripts/ ./scripts/
COPY pytest.ini .

RUN chmod +x /app/scripts/docker-entrypoint.sh

EXPOSE 8501

ENTRYPOINT ["/app/scripts/docker-entrypoint.sh"]

# Default command — overridden by docker-compose per service
CMD ["python", "-m", "src.scheduler", "--limit", "1"]
