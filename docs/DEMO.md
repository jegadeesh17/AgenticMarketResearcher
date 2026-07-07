# Retail Competitive Intelligence — 5-Minute Demo

## Prerequisites
```powershell
cd AgenticMarketResearcher
pip install -r requirements.txt
playwright install chromium
cp .env.example .env   # OPENROUTER_API_KEY
```

## Demo Flow

### 1. Run pipeline once (2 min)
```powershell
python -m src.scheduler --once --limit 1
```
Explain: Playwright scrapes retail news → LLM extracts brand/category/event → SQLite/Postgres.

### 2. Dashboard (1 min)
```powershell
streamlit run app/app.py
```
Filter by `Flipkart` or `Myntra`. Show structured events table.

### 3. API (1 min)
```powershell
uvicorn api.main:app --port 8001
```
```powershell
curl http://localhost:8001/health
curl "http://localhost:8001/events?brand=Flipkart"
curl http://localhost:8001/metrics
```

## Interview Pitch
*"I built an agentic competitive intelligence pipeline for e-commerce. It scrapes retail news, uses an LLM as a deterministic JSON parser with Pydantic validation, stores structured events, and serves them via FastAPI."*
