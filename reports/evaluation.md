# Pipeline Evaluation Report

## Parse Success Rate
See `logs/pipeline_metrics.json` after running:
```powershell
python -m src.scheduler --once --limit 1
```

## Metrics Tracked
- `scraped` — articles discovered
- `parsed` — successful LLM JSON extractions
- `parse_failures` — scrape count minus parsed count
- `parse_success_rate` — parsed / scraped

## Target
- Parse success rate ≥ 85% on a batch of 10+ articles (when API quota allows)

## Interview Note
Disclose OpenRouter quota limits. Use `scripts/scrape_to_csv.py` for scrape-only demos without API burn.
