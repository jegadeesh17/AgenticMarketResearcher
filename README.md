# Agentic Market Researcher
---
### **Project Overview**
Agentic Market Researcher is an autonomous data pipeline that scrapes unstructured financial news from Yahoo Finance, uses an OpenRouter LLM as a deterministic JSON parser, validates output with Pydantic, stores records in SQLite (dev) or PostgreSQL (prod), and serves a Streamlit market-intelligence dashboard with Plotly sentiment charts.

**Interview pitch:** *"I built an agentic data pipeline. Playwright scrapes unstructured news, an LLM via OpenRouter performs zero-shot extraction and sentiment analysis, Pydantic validates output, and SQLAlchemy stores it for a real-time intelligence dashboard."*

**Repository:** [github.com/jegadeesh17/AgenticMarketResearcher](https://github.com/jegadeesh17/AgenticMarketResearcher)  
**Full specification:** [docs/PROJECT_SPEC.md](docs/PROJECT_SPEC.md)  
**Learning log:** [docs/PHASE_LOG.md](docs/PHASE_LOG.md)

---
### **Key Features**
- Playwright headless scraping of Yahoo Finance news (ticker pages + keyword search)
- OpenRouter LLM structured JSON extraction with Pydantic validation and retry logic
- SQLAlchemy persistence with deduplication by `source_url`
- APScheduler pipeline — scrape → parse → save every 6 hours (or `--once`)
- Streamlit dashboard with keyword/ticker filters and Plotly sentiment charts
- Bulk raw scrape to CSV (`scripts/scrape_to_csv.py`) to save API quota
- Checkpoint tests per phase (`pytest tests/test_phaseN_*.py`)

---
### **Dataset**
- **No static dataset** — data is collected dynamically from live web sources.
- **Source:** Yahoo Finance quote news pages and Yahoo News finance search.
- **Watch keywords (default):** `NVDA`, `AAPL`, `META`, `Google` (mapped to `GOOGL`).
- **Dev storage:** SQLite at `data/finresearch.db` (gitignored).
- **Raw scrape export:** `data/scraped_raw.csv` via `scripts/scrape_to_csv.py` (gitignored).
- **Recommended volume:** 20–40 parsed rows for a strong demo; minimum 5 for dashboard.

---
### **Project Structure**
```text
AgenticMarketResearcher/
├── app/app.py                  # Streamlit dashboard
├── data/                       # SQLite DB and CSV exports (gitignored)
├── docs/
│   ├── PROJECT_SPEC.md         # Master technical specification
│   ├── PHASE_LOG.md            # Per-phase learning notes
│   └── DATA_CLEANING_RULES.md  # Agent rules for raw CSV cleaning
├── notebooks/                  # 10-step orchestration notebook
├── scripts/scrape_to_csv.py    # Manual bulk scrape → CSV
├── src/                        # Core Python modules
├── tests/                      # Phase checkpoint tests
├── docker-compose.yml          # PostgreSQL (Phase 7)
├── requirements.txt
├── .env.example
└── README.md
```

---
### **How It Works**
1. **Scrape** — Playwright discovers article links per watch keyword and extracts raw body text (`src/scraper.py`).
2. **Parse** — OpenRouter LLM returns structured JSON; Pydantic validates `FinancialNewsItem` (`src/ai_agent.py`).
3. **Store** — SQLAlchemy saves to `financial_news` table; duplicates skipped by URL (`src/database.py`).
4. **Schedule** — `run_pipeline()` orchestrates the full flow; APScheduler runs it every 6 hours (`src/pipeline.py`, `src/scheduler.py`).
5. **Visualize** — Streamlit reads from the database and renders metrics, news table, and sentiment charts (`app/app.py`).

---
### **Build Progress**
| Phase | Name | Status |
|-------|------|--------|
| 1 | Project Setup & MLOps | ✅ Complete |
| 2 | Scraper (Playwright) | ✅ Complete |
| 3 | LLM Parsing Agent (OpenRouter) | ✅ Complete |
| 4 | Data Storage | ✅ Complete |
| 5 | Automation (Scheduler) | ✅ Complete |
| 6 | Streamlit Dashboard | ✅ Complete |
| 7 | Containerization (Docker) | ✅ Complete |

Run all unit tests: `pytest -v`  
Full spec and acceptance criteria: [docs/PROJECT_SPEC.md](docs/PROJECT_SPEC.md)

---
### **Interactive Application Deployment**
```bash
cd AgenticMarketResearcher
pip install -r requirements.txt
playwright install chromium
cp .env.example .env   # add OPENROUTER_API_KEY
streamlit run app/app.py
```

Run one pipeline cycle (scrape → parse → save):
```bash
python -m src.scheduler --once --limit 1
```

---
### **Technology Stack**
- Playwright — headless browser scraping
- OpenRouter API — LLM structured JSON parsing (`openrouter/free`)
- Pydantic v2 — schema validation
- SQLAlchemy — ORM (SQLite dev / PostgreSQL prod)
- APScheduler — scheduled pipeline runs
- Streamlit + Plotly — dashboard and sentiment charts
- pytest — phase checkpoint tests
- Docker — full stack containerization (Phase 7)

---
### **Getting Started**
### **1. Clone Repository**
```bash
git clone https://github.com/jegadeesh17/AgenticMarketResearcher.git
cd AgenticMarketResearcher
```

### **2. Install Dependencies**
```bash
python -m venv venv
# Windows: venv\Scripts\activate
# macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
playwright install chromium
cp .env.example .env
```
Edit `.env` — set `OPENROUTER_API_KEY` from [openrouter.ai/keys](https://openrouter.ai/keys).

### **3. Run Checkpoint Tests**
```bash
pytest tests/test_phase1_setup.py -v
pytest -v   # all unit tests (skips integration by default)
```

### **4. Fill the Database**
```bash
python -m src.scheduler --once --limit 1
```

### **5. Launch Dashboard**
```bash
streamlit run app/app.py
```

**Optional — bulk scrape without API calls:**
```bash
python scripts/scrape_to_csv.py --limit 10
```

**Troubleshooting:**
- Docker virtualization error → use SQLite (`DATABASE_URL=sqlite:///data/finresearch.db` in `.env`).
- Playwright `Executable doesn't exist` → run `playwright install chromium` (scraper also falls back to Edge/Chrome).

---
### **Example Use Case**
Track NVDA, AAPL, META, and Google news automatically. The pipeline scrapes fresh articles, extracts company, ticker, sentiment, and summary via LLM, stores them in the database, and the Streamlit dashboard shows a sentiment breakdown by keyword with filterable news rows — useful for market-intelligence demos and interviews.

---
### **Docker Deployment (Phase 7)**
Requires Docker Desktop with virtualization enabled (SVM / VT-x in BIOS).

```bash
cp .env.example .env   # set OPENROUTER_API_KEY
docker compose up -d --build
docker compose ps
```

| Service | URL / role |
|---------|------------|
| Dashboard | http://localhost:8501 |
| PostgreSQL | `localhost:5432` (user/db: `finresearch`) |
| Pipeline | Runs scheduler every 6 hours (`--limit 1` per keyword) |

Stop stack: `docker compose down`

---
### **Future Improvements**
- DVC for database dump versioning
- FastAPI inference endpoint for programmatic access
- CI workflow: build image + run unit tests on push

---
### **Contributors**
jegadeesh17

---
### **License**
MIT
