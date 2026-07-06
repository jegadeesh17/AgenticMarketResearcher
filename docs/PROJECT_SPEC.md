# Agentic Market Researcher — Technical Specification

---

## Document Control

| Field | Value |
|-------|-------|
| **Document** | PROJECT_SPEC.md |
| **Version** | 1.2 |
| **Status** | Active — all phases complete (1–7) |
| **Last updated** | 2026-07-06 |
| **Repository** | [github.com/jegadeesh17/AgenticMarketResearcher](https://github.com/jegadeesh17/AgenticMarketResearcher) |
| **Project folder** | `AgenticMarketResearcher` |
| **Related docs** | [README.md](../README.md), [PHASE_LOG.md](./PHASE_LOG.md), [DATA_CLEANING_RULES.md](./DATA_CLEANING_RULES.md) |

---

## 1. Executive Summary

This project delivers an **autonomous agentic data pipeline** for financial market intelligence. Unstructured news is scraped from Yahoo Finance, parsed into structured records by an OpenRouter LLM, validated with Pydantic, persisted via SQLAlchemy, scheduled with APScheduler, and visualized in a Streamlit dashboard.

**Interview pitch:**

> *"I built an autonomous agentic data pipeline. Playwright scrapes unstructured financial news, an LLM performs zero-shot entity extraction and sentiment analysis, Pydantic validates output, and SQLAlchemy stores it for a real-time intelligence dashboard."*

---

## 2. Scope

### 2.1 In Scope

| # | Capability |
|---|------------|
| 1 | Headless web scraping of Yahoo Finance news |
| 2 | LLM-based structured extraction (company, ticker, sentiment, summary, entities) |
| 3 | Pydantic validation and retry on malformed LLM output |
| 4 | SQLite (dev) and PostgreSQL (prod) persistence |
| 5 | Scheduled end-to-end pipeline execution |
| 6 | Streamlit dashboard with filters and Plotly charts |
| 7 | Docker containerization of full stack (Phase 7) |
| 8 | Per-phase pytest checkpoint tests |

### 2.2 Out of Scope

- Real-time stock price feeds or trading execution
- Local LLM inference (OpenRouter is the locked provider)
- Multi-user authentication for the dashboard
- Production-grade rate-limiting beyond scrape `limit` controls

---

## 3. Requirements

### 3.1 Functional Requirements

| ID | Requirement | Module | Status |
|----|-------------|--------|--------|
| FR-01 | Load configuration from `.env` | `src/config.py` | ✅ |
| FR-02 | Scrape articles per watch keyword | `src/scraper.py` | ✅ |
| FR-03 | Extract article body (min 50 chars) | `src/scraper.py` | ✅ |
| FR-04 | Parse raw text to `FinancialNewsItem` via LLM | `src/ai_agent.py` | ✅ |
| FR-05 | Retry LLM parse up to 3 times on failure | `src/ai_agent.py` | ✅ |
| FR-06 | Persist items; dedupe by `source_url` | `src/database.py` | ✅ |
| FR-07 | Run scrape → parse → save pipeline | `src/pipeline.py` | ✅ |
| FR-08 | Schedule pipeline every N hours | `src/scheduler.py` | ✅ |
| FR-09 | Dashboard: news table, sentiment chart, filters | `app/app.py` | ✅ |
| FR-10 | Export raw scrape to CSV (no LLM) | `scripts/scrape_to_csv.py` | ✅ |
| FR-11 | Containerized full stack | `Dockerfile`, `docker-compose.yml` | ✅ |

### 3.2 Non-Functional Requirements

| ID | Requirement | Target |
|----|-------------|--------|
| NFR-01 | Unit tests complete in &lt; 30 s (no integration) | `pytest -v` |
| NFR-02 | Secrets never committed | `.env` gitignored |
| NFR-03 | LLM article input truncated | 4,000 characters |
| NFR-04 | OpenRouter HTTP timeout | 15 s connect / 45 s read |
| NFR-05 | Dashboard loads with ≥ 1 DB row | Smoke test |
| NFR-06 | Pipeline failure on one article does not abort batch | Error isolation |

---

## 4. Architecture

### 4.1 System Context

```text
┌──────────────┐     ┌─────────────┐     ┌──────────────┐
│ Yahoo Finance│────▶│  Playwright │────▶│  RawArticle  │
│   (web)      │     │  scraper    │     │  (messy text)│
└──────────────┘     └─────────────┘     └──────┬───────┘
                                                │
                       ┌─────────────┐          │
                       │  OpenRouter │◀─────────┘
                       │  LLM API    │
                       └──────┬──────┘
                              │
                       ┌──────▼───────┐     ┌──────────────┐
                       │   Pydantic   │────▶│  SQLite / PG │
                       │  validation  │     │  database    │
                       └──────────────┘     └──────┬───────┘
                                                  │
                       ┌──────────────┐           │
                       │  Streamlit   │◀──────────┘
                       │  dashboard   │
                       └──────────────┘
```

### 4.2 Development Model

| Layer | Path | Role |
|-------|------|------|
| Orchestrator | `notebooks/AgenticMarketResearcher.ipynb` | Step-by-step lab; calls `src/` |
| Backend | `src/*.py` | Production logic; unit-tested |
| UI | `app/app.py` | Streamlit dashboard |
| Spec | `docs/PROJECT_SPEC.md` | This document |
| Learning log | `docs/PHASE_LOG.md` | Per-phase notes |

### 4.3 Data Flow

```text
WATCH_KEYWORDS (NVDA, AAPL, META, Google)
       │
       ▼  Playwright — src/scraper.py
  list[RawArticle]
       │
       ▼  OpenRouter — src/ai_agent.py
  FinancialNewsItem
       │
       ▼  SQLAlchemy — src/database.py
  financial_news table
       │
       ▼  Streamlit + Plotly — app/app.py
  Market Intelligence Dashboard
```

### 4.4 Notebook ↔ Phase Mapping

| Notebook Step | Phase | Backend Module |
|---------------|-------|----------------|
| Step 1: Problem Definition | 1 | `src/config.py` |
| Step 2: Data Collection | 2 | `src/scraper.py` |
| Step 3: Data Cleaning | 2–3 | normalize `RawArticle.raw_text` |
| Step 4: Feature Engineering | 3 | `src/ai_agent.py` |
| Step 5: Train-Test Split | 3–4 | schema validation |
| Steps 6–9: Model tuning | 3 | prompt / retry tuning |
| Step 10: Deployment | 5–7 | scheduler + Streamlit + Docker |

---

## 5. Configuration & Decisions Log

| Decision | Status | Value |
|----------|--------|-------|
| Project folder name | ✅ Locked | `AgenticMarketResearcher` |
| Companies to track | ✅ Locked | `NVDA`, `AAPL`, `META`, `Google` (→ `GOOGL`) |
| News source | ✅ Locked | Yahoo Finance quote news + Yahoo News search |
| LLM provider | ✅ Locked | **OpenRouter** (`openrouter/free`) |
| Dev database | ✅ Locked | SQLite (`sqlite:///data/finresearch.db`) |
| Prod database | ⏳ Phase 7 | PostgreSQL via Docker |
| Scrape interval | ✅ Locked | 6 hours (default) |
| Docker / virtualization | ⏳ Blocked | Enable SVM in BIOS before Phase 7 |

### Environment Variables (`.env`)

```env
LLM_PROVIDER=openrouter
OPENROUTER_API_KEY=sk-or-v1-...
OPENROUTER_MODEL=openrouter/free
LLM_MAX_RETRIES=3
DATABASE_URL=sqlite:///data/finresearch.db
WATCH_KEYWORDS=NVDA,AAPL,META,Google
SCRAPE_INTERVAL_HOURS=6
```

---

## 6. Data Model

### 6.1 `RawArticle` (scraper output)

| Field | Type | Constraints |
|-------|------|-------------|
| `keyword` | `str` | Search keyword used |
| `title` | `str` | min length 1 |
| `url` | `HttpUrl` | Yahoo Finance article URL |
| `raw_text` | `str` | min 50 characters |
| `scraped_at` | `datetime` | UTC default |

### 6.2 `FinancialNewsItem` (LLM parser output)

| Field | Type | Constraints |
|-------|------|-------------|
| `company` | `str` | required |
| `ticker` | `str \| null` | 1–5 letter symbol or null |
| `sentiment` | enum | `BULLISH`, `BEARISH`, `NEUTRAL` |
| `summary` | `str` | min 10 characters |
| `key_entities` | `list[str]` | min 1 item |
| `source_url` | `str \| null` | from `RawArticle.url` |
| `keyword` | `str \| null` | from `RawArticle.keyword` |
| `parsed_at` | `datetime` | UTC default |

### 6.3 `financial_news` Table (ORM)

| Column | Type | Notes |
|--------|------|-------|
| `id` | Integer PK | autoincrement |
| `company` | String | |
| `ticker` | String, nullable | |
| `sentiment` | String | BULLISH / BEARISH / NEUTRAL |
| `summary` | Text | |
| `key_entities` | JSON / Text | serialized list |
| `source_url` | String, unique | dedupe on insert |
| `keyword` | String | |
| `scraped_at` | DateTime | |
| `parsed_at` | DateTime | |
| `created_at` | DateTime | server default |

---

## 7. Module Interface Summary

### 7.1 Scraper (`src/scraper.py`)

| Function | Purpose |
|----------|---------|
| `discover_article_links(page, keyword, limit)` | Find article URLs |
| `extract_article_body(page, url)` | Pull raw text |
| `scrape_keyword(keyword, limit=10)` | Scrape one keyword |
| `scrape_keywords(keywords, limit_per_keyword=10)` | Batch scrape |

### 7.2 LLM Agent (`src/ai_agent.py`)

| Function | Purpose |
|----------|---------|
| `parse_article(article) -> FinancialNewsItem` | Single article |
| `parse_articles(articles) -> list[FinancialNewsItem]` | Batch with skip-on-fail |
| `_call_llm(prompt) -> str` | Raw JSON from OpenRouter |
| `_parse_with_retry(article, max_retries=3)` | Validate + retry |

### 7.3 Database (`src/database.py`)

| Function | Purpose |
|----------|---------|
| `init_db()` | Create tables |
| `save_news_items(items) -> (saved, skipped)` | Persist with dedupe |
| `get_latest_news(limit, keyword=None)` | Read recent rows |
| `get_news_items(limit, keyword=None, ticker=None)` | Filtered read |
| `get_db_stats()` | Counts for health / dashboard |

### 7.4 Pipeline (`src/pipeline.py`, `src/scheduler.py`)

| Function / CLI | Purpose |
|----------------|---------|
| `run_pipeline(limit_per_keyword=10)` | Full scrape → parse → save |
| `python -m src.scheduler --once --limit N` | Single run |
| `python -m src.scheduler --limit N` | Every 6 hours |

---

## 8. Implementation Roadmap

**Gate rule:** Do not start phase *N+1* until phase *N* checkpoint tests pass.

| Phase | Name | Status | Checkpoint |
|-------|------|--------|------------|
| **1** | Project Setup & MLOps | ✅ Complete | `pytest tests/test_phase1_setup.py -v` |
| **2** | Scraper (Playwright) | ✅ Complete | `pytest tests/test_phase2_scraper.py -v` |
| **3** | LLM Parsing Agent | ✅ Complete | `pytest tests/test_phase3_agent.py -v` |
| **4** | Data Storage | ✅ Complete | `pytest tests/test_phase4_database.py -v` |
| **5** | Automation (Scheduler) | ✅ Complete | `pytest tests/test_phase5_scheduler.py -v` |
| **6** | Streamlit Dashboard | ✅ Complete | `pytest tests/test_phase6_dashboard.py -v` |
| **7** | Containerization (Docker) | ✅ Complete | `pytest tests/test_phase7_docker.py -v` |

**Status legend:** ⬜ Pending → 🟡 In Progress → ✅ Complete

---

## 9. Phase Acceptance Criteria

### Phase 1 — Setup ✅

- [x] `pytest tests/test_phase1_setup.py -v` passes
- [x] Packages importable; `Settings` loads from `.env`
- [x] SQLite connection works
- [ ] Docker PostgreSQL *(deferred — virtualization disabled in BIOS)*

### Phase 2 — Scraper ✅

- [x] Unit tests pass (mocked Playwright)
- [x] Integration tests pass (live network)
- [x] Each article has title, URL, body ≥ 50 characters

### Phase 3 — LLM Agent ✅

- [x] `pytest tests/test_phase3_agent.py -v` passes
- [x] Invalid JSON triggers retry (mocked)
- [x] `sentiment` always `BULLISH | BEARISH | NEUTRAL`
- [x] OpenRouter provider locked in config

### Phase 4 — Database ✅

- [x] `pytest tests/test_phase4_database.py -v` passes
- [x] `init_db()` creates `data/finresearch.db`
- [x] Duplicate `source_url` does not create duplicate rows

### Phase 5 — Scheduler ✅

- [x] `pytest tests/test_phase5_scheduler.py -v` passes
- [x] `run_pipeline()` executes end-to-end
- [x] Single-article failure does not crash pipeline

### Phase 6 — Dashboard ✅

- [x] `pytest tests/test_phase6_dashboard.py -v` passes
- [x] Dashboard loads with ≥ 1 DB row
- [x] Keyword filter works; Plotly chart renders

**Launch:** `streamlit run app/app.py`

### Phase 7 — Docker ✅

- [x] `Dockerfile` with Playwright base image
- [x] `docker compose` defines `db`, `pipeline`, `dashboard` services
- [x] Dashboard at `http://localhost:8501`
- [x] `pytest tests/test_phase7_docker.py -v` passes (unit tests)
- [ ] `docker compose up -d --build` *(requires BIOS virtualization enabled)*

**Launch:**
```bash
docker compose up -d --build
```

---

## 10. Testing Strategy

| Type | Marker | When to Run |
|------|--------|-------------|
| Unit | default | Every change — fast, no network |
| Integration | `@pytest.mark.integration` | After scraper/LLM changes |
| Docker | Phase 7 | Requires Docker engine |

```bash
pytest -v                    # unit tests only (default)
pytest -m integration -v     # live API / scrape tests
```

---

## 11. Deployment

### 11.1 Local Development (current)

```bash
pip install -r requirements.txt
playwright install chromium
cp .env.example .env
python -m src.scheduler --once --limit 1
streamlit run app/app.py
```

### 11.2 Production Target (Phase 7)

| Service | Image / Build | Port |
|---------|---------------|------|
| `db` | `postgres:16-alpine` | 5432 |
| `pipeline` | build `Dockerfile` | — |
| `dashboard` | build `Dockerfile`, cmd streamlit | 8501 |

---

## 12. Risks & Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| OpenRouter rate limits (429) | Parse failures | `--limit 1`, `openrouter/free`, retry logic |
| Playwright browser missing | Scrape fails | `playwright install chromium`; Edge/Chrome fallback |
| Docker blocked (no VT-x/SVM) | No PostgreSQL locally | SQLite dev mode |
| LLM malformed JSON | Missing rows | 3× retry + Pydantic validation |
| Yahoo DOM changes | Empty scrapes | Multiple CSS selectors; integration tests |

---

## 13. File Manifest

```text
AgenticMarketResearcher/
├── app/app.py
├── data/                       # gitignored (SQLite, CSV)
├── docs/
│   ├── PROJECT_SPEC.md
│   ├── PHASE_LOG.md
│   └── DATA_CLEANING_RULES.md
├── notebooks/AgenticMarketResearcher.ipynb
├── scripts/scrape_to_csv.py
├── src/
│   ├── config.py
│   ├── schemas.py
│   ├── scraper.py
│   ├── ai_agent.py
│   ├── models.py
│   ├── database.py
│   ├── dashboard.py
│   ├── pipeline.py
│   └── scheduler.py
├── tests/test_phase1_setup.py … test_phase7_docker.py
├── docker-compose.yml
├── Dockerfile                  # Phase 7
├── .env.example
├── requirements.txt
├── pytest.ini
└── README.md
```

---

## 14. Open Items

| # | Item | Owner | Needed By |
|---|------|-------|-----------|
| 1 | Enable BIOS virtualization (SVM / VT-x) to run `docker compose up` | User | Local Docker |
| 2 | Grow dataset to 20–40 rows | User | Demo quality |

---

## 15. Revision History

| Date | Version | Change |
|------|---------|--------|
| 2026-07-06 | 1.0 | Initial spec; Phases 1–2 complete |
| 2026-07-06 | 1.1 | Industry-standard restructure; Phases 1–6 marked complete; OpenRouter locked; stale content corrected |
| 2026-07-06 | 1.2 | Phase 7 Docker — Dockerfile, full compose stack, checkpoint tests |
