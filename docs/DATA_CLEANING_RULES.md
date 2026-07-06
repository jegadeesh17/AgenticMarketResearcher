# Data Cleaning Rules — Agent Instructions

Use this document when cleaning **raw scraped CSV** files (e.g. `data/scraped_raw.csv`) produced by `scripts/scrape_to_csv.py`.

**Input columns:** `keyword`, `title`, `url`, `raw_text`, `scraped_at`, `char_count`  
**Output:** cleaned CSV with the same columns (invalid rows removed or fixed).

---

## 1. Dataset size targets

| Tier | Rows | Purpose |
|------|------|---------|
| **Minimum** | ≥ 5 | Dashboard demo works (`ready_for_dashboard`) |
| **Recommended** | **20–40** | ~5–10 articles per watch keyword (4 keywords → 20–40 rows) |
| **Strong demo** | **50–100** | Meaningful sentiment trends and keyword comparisons |
| **Interview-grade** | **100+** | Shows pipeline scale; export via repeated scrapes with `--append` |

### Current project baseline (check before cleaning)

```powershell
python -c "from src.database import get_db_stats; print(get_db_stats())"
```

As of last pipeline run: **5 parsed rows** in SQLite (~12 KB). Parsed text is small (~700 chars total summaries); raw scrape CSV is much larger (~2–15 KB per article body).

### How to grow raw data (no LLM cost)

```powershell
python scripts/scrape_to_csv.py --limit 10
python scripts/scrape_to_csv.py --limit 10 --append   # dedupe by URL
```

---

## 2. Row-level validation (drop row if fails)

| Rule | Condition | Action |
|------|-----------|--------|
| **R1 — Required fields** | `keyword`, `title`, `url`, `raw_text` must be non-empty after strip | **DROP** |
| **R2 — Title length** | `len(title.strip()) >= 25` | **DROP** (matches `scraper.MIN_TITLE_LEN`) |
| **R3 — Body length** | `len(raw_text.strip()) >= 50` | **DROP** (matches `scraper.MIN_BODY_LEN` and `RawArticle` schema) |
| **R4 — Valid URL** | URL must start with `https://` and contain `finance.yahoo.com` | **DROP** |
| **R5 — Duplicate URL** | Same `url` appears more than once | **KEEP FIRST** (by `scraped_at` ascending), drop rest |
| **R6 — Duplicate title+keyword** | Same `title` + `keyword` pair | **KEEP FIRST**, drop rest |

---

## 3. Text normalization (apply to every kept row)

| Rule | Transformation |
|------|----------------|
| **N1 — Whitespace** | Collapse runs of spaces/tabs/newlines to a single space in `title` and `raw_text`; strip leading/trailing whitespace |
| **N2 — Yahoo noise** | Remove trailing boilerplate if present: `Oops, something went wrong Tip: Try a valid symbol` and everything after it |
| **N3 — HTML entities** | Decode `&amp;` → `&`, `&#39;` → `'`, `&quot;` → `"` |
| **N4 — Control characters** | Remove `\x00`–`\x1f` except newline (then apply N1) |
| **N5 — Title cleanup** | Strip trailing ` - Yahoo Finance`, ` \| Yahoo Finance` from title |

---

## 4. Field normalization

| Rule | Field | Rule |
|------|-------|------|
| **F1 — Keyword** | `keyword` | Strip whitespace; preserve original casing from scrape (e.g. `Google`, `NVDA`) |
| **F2 — URL** | `url` | Strip query string (`?...`) and fragment (`#...`); lowercase host only |
| **F3 — scraped_at** | `scraped_at` | Parse as ISO-8601 UTC; if invalid, set to current UTC |
| **F4 — char_count** | `char_count` | Recompute as `len(raw_text)` after all text rules |

---

## 5. Quality flags (optional columns to add)

Add these columns in cleaned output for downstream review:

| Column | Type | Logic |
|--------|------|-------|
| `is_short_body` | bool | `char_count < 200` — may parse poorly |
| `is_very_long` | bool | `char_count > 8000` — truncate before LLM (pipeline uses 4000 chars) |
| `needs_review` | bool | `True` if `is_short_body` or title contains `Sign in` / `Subscribe` |

Do **not** drop rows solely for flags unless `needs_review` and body &lt; 50 chars after cleaning.

---

## 6. Pre-LLM truncation (for parse step, not CSV cleaning)

When sending `raw_text` to OpenRouter:

- Truncate to **first 4,000 characters** (matches `src/ai_agent.py`)
- Prefer truncating at sentence boundary (last `. ` before 4,000)

---

## 7. Post-parse validation (after LLM)

When cleaning **parsed** data (structured JSON / DB export), enforce `FinancialNewsItem` rules:

| Field | Rule |
|-------|------|
| `company` | Non-empty string, min 1 char |
| `ticker` | Uppercase 1–5 letters, or `null` for private companies; map `Google` → `GOOGL` |
| `sentiment` | Exactly `BULLISH`, `BEARISH`, or `NEUTRAL` |
| `summary` | Min 10 characters; strip HTML |
| `key_entities` | Non-empty list; default to `[company]` if empty |
| `source_url` | Must match a row in cleaned raw CSV `url` column |
| `keyword` | Must match scrape `keyword` |

Invalid parse rows: **retry LLM up to 3×**, then **DROP** and log URL.

---

## 8. Agent workflow (copy-paste prompt)

```
You are cleaning financial news scrape data for AgenticMarketResearcher.

Read docs/DATA_CLEANING_RULES.md and apply ALL rules in order:
1. Drop invalid rows (R1–R6)
2. Normalize text (N1–N5)
3. Normalize fields (F1–F4)
4. Add quality flags (section 5)
5. Deduplicate by url (R5)

Input:  data/scraped_raw.csv
Output: data/scraped_clean.csv

Print a summary: rows in, rows out, dropped by reason, final file size KB.
Do not call the LLM. Do not modify the SQLite database unless I ask.
```

---

## 9. Suggested cleaned CSV schema

```
keyword,title,url,raw_text,scraped_at,char_count,is_short_body,is_very_long,needs_review
```

---

## 10. Quick size reference

| Asset | Typical size |
|-------|----------------|
| SQLite DB (5 parsed rows) | ~12 KB |
| One raw article body | ~2–15 KB text |
| 40-article raw CSV | ~200 KB – 1 MB |
| 40 parsed summaries in DB | ~5–15 KB text |

Target **20–40 raw articles** before a bulk parse run to stay within OpenRouter free tier (~50 req/day).
