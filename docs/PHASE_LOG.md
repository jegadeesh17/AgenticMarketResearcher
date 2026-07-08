# Phase Log — Agentic Market Researcher

> Full build specification: [PROJECT_SPEC.md](./PROJECT_SPEC.md)

Use this file to capture what you learned each phase.

---

## Phase 1 — Project Setup & MLOps Foundation

**Started:** 2026-07-06

### What we built
- Renamed project to `AgenticMarketResearcher` (3-word folder name)
- Pinned `requirements.txt`
- `docker-compose.yml` for PostgreSQL
- `src/config.py` — settings from `.env`
- `tests/test_phase1_setup.py` — checkpoint tests

### Concepts
- **Pinned dependencies:** Same versions everywhere → reproducible builds
- **`.env` vs `.env.example`:** Secrets stay local; example documents required vars
- **Pydantic Settings:** Type-safe config with defaults and validation
- **Checkpoint tests:** Each phase has pytest file; skipped tests = action items

### Your inputs
- **Companies:** Anthropic, SpaceX (private — keyword search, not ticker pages)
- **Docker:** installing Docker Desktop
- **LLM:** OpenRouter (`openrouter/free`)

### Checkpoint command
```powershell
pytest tests/test_phase1_setup.py -v
```

---

## Phase 2 — Scraper
**Completed:** 2026-07-06

### What we built
- `src/scraper.py` — Yahoo News search → Playwright article extraction
- `src/schemas.py` — `RawArticle` Pydantic model
- Notebook Step 2 runs `scrape_keywords(["Anthropic", "SpaceX"])`

### Concepts
- **Private companies** have no ticker page — we search by **keyword** via Yahoo News
- **Playwright** renders JS pages; `requests` alone often fails on finance sites
- **Messy text is OK** at this stage — the LLM structures it in Phase 3
- **Notebook orchestrates, src implements** — your preferred workflow

### Checkpoint
```powershell
pytest tests/test_phase2_scraper.py -v
pytest tests/test_phase2_scraper.py -m integration
```
All 7 tests passed.

---

## Phase 3 — LLM Agent
**Completed:** 2026-07-06

### What we built
- `src/ai_agent.py` — **OpenRouter** structured JSON parser (Gemini optional)
- `FinancialNewsItem` schema with sentiment enum
- Notebook Steps 3–4 wired

### Concepts
- LLM as **parser**, not chatbot — strict JSON via OpenRouter `json_schema`
- **Pydantic** validates LLM output; retries up to 3× on failure
- Free tier: `openrouter/free` auto-picks an available free model (~50 req/day)

### Checkpoint
6 unit tests passed. Set `OPENROUTER_API_KEY` in `.env` for live integration test.

---

## Phase 4 — Database
**Completed:** 2026-07-06

### What we built
- `src/models.py` — `FinancialNews` SQLAlchemy ORM
- `src/database.py` — `init_db`, `save_news_items`, `get_latest_news`
- Notebook Step 5 — save parsed items + read-back
- SQLite file: `data/finresearch.db`

### Concepts
- **Pydantic → ORM → DB** — two layers: validation vs persistence
- **Dedupe by `source_url`** — re-running pipeline won't duplicate rows
- **Same code works for PostgreSQL** later — only `DATABASE_URL` changes

### Checkpoint
7 tests passed.

---

## Phase 5 — Scheduler
**Completed:** 2026-07-06

### What we built
- `src/pipeline.py` — scrape → parse → save in one call
- `src/scheduler.py` — APScheduler every 6h or `--once`
- `get_db_stats()` — row counts for health checks

---

## Phase 6 — Dashboard
**Completed:** 2026-07-06

### What we built
- `app/app.py` — Streamlit UI: metrics, Plotly sentiment chart, news table
- `src/dashboard.py` — `load_dashboard_data`, `build_sentiment_chart` (unit-testable)
- `get_news_items()` — keyword + ticker filters for sidebar search
- Sidebar: keyword dropdown, ticker text filter, refresh button

### Concepts
- **Read-heavy dashboard** — no writes from UI; pipeline fills DB
- **Plotly grouped bar** — sentiment counts per watch keyword
- **`@st.cache_data`** — avoids hammering SQLite on every widget interaction

### Checkpoint
`pytest tests/test_phase6_dashboard.py -v`

---

## Phase 7 — Docker
**Completed:** 2026-07-06

### What we built
- `Dockerfile` — Playwright Python base image, all app deps
- `docker-compose.yml` — PostgreSQL + pipeline scheduler + Streamlit dashboard
- `scripts/wait_for_db.py` — blocks until Postgres is healthy
- `scripts/docker-entrypoint.sh` — init DB tables then run service command
- `tests/test_phase7_docker.py` — file/content checks + optional `docker compose config`

### Concepts
- **One image, two services** — same build; different `command` in compose
- **Service DNS** — pipeline/dashboard use `@db:5432` inside the Docker network
- **Healthcheck** — `depends_on: condition: service_healthy` avoids race on startup

### Checkpoint
`pytest tests/test_phase7_docker.py -v`

### Run (when Docker Desktop works)
```bash
docker compose up -d --build
```
Dashboard: http://localhost:8501
