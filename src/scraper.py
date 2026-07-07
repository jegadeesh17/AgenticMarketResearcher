"""
Playwright scraper for Yahoo Finance news.

Discovery: Yahoo News search (finance vertical)
Extraction: Playwright opens each article and pulls raw text from the page.
"""

from __future__ import annotations

import logging
import re
from urllib.parse import quote

from playwright.sync_api import Browser, Page, Playwright, sync_playwright

from src.schemas import RawArticle

logger = logging.getLogger(__name__)

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
YAHOO_NEWS_SEARCH = "https://news.search.yahoo.com/search?p={query}"
YAHOO_QUOTE_NEWS = "https://finance.yahoo.com/quote/{ticker}/news/"
FINANCE_HOST = "finance.yahoo.com"
MIN_TITLE_LEN = 25
MIN_BODY_LEN = 50

# Map display names to Yahoo Finance tickers
TICKER_ALIASES: dict[str, str] = {
    "GOOGLE": "GOOGL",
    "ALPHABET": "GOOGL",
}


def _resolve_ticker(keyword: str) -> str | None:
    """Return Yahoo ticker if keyword is a public stock symbol or alias."""
    key = keyword.strip().upper()
    if key in TICKER_ALIASES:
        return TICKER_ALIASES[key]
    if re.fullmatch(r"[A-Z]{1,5}", key):
        return key
    return None


def _collect_finance_links(page: Page, limit: int) -> list[tuple[str, str]]:
    results: list[tuple[str, str]] = []
    seen: set[str] = set()
    for anchor in page.locator('a[href*="/news/"], a[href*="/m/"]').all():
        href = anchor.get_attribute("href") or ""
        if href.startswith("/"):
            href = f"https://finance.yahoo.com{href}"
        href = _normalize_url(href, finance_only=True)
        title = (anchor.inner_text() or "").strip()
        if not href or not title or len(title) < MIN_TITLE_LEN:
            continue
        if href in seen:
            continue
        seen.add(href)
        results.append((href, title))
        if len(results) >= limit:
            break
    return results


def discover_article_links(page: Page, keyword: str, limit: int = 10) -> list[tuple[str, str]]:
    """Return (url, title) pairs — ticker quote/news page or Yahoo News search."""
    ticker = _resolve_ticker(keyword)
    if ticker:
        page.goto(
            YAHOO_QUOTE_NEWS.format(ticker=ticker),
            wait_until="domcontentloaded",
            timeout=60_000,
        )
        page.wait_for_timeout(2_500)
        results = _collect_finance_links(page, limit)
        if results:
            logger.info("Discovered %s articles for ticker=%r", len(results), ticker)
            return results

    search_url = YAHOO_NEWS_SEARCH.format(query=quote(keyword))
    page.goto(search_url, wait_until="domcontentloaded", timeout=60_000)
    page.wait_for_timeout(2_500)

    results: list[tuple[str, str]] = []
    seen: set[str] = set()
    for anchor in page.locator("a").all():
        href = _normalize_url(anchor.get_attribute("href") or "", finance_only=False)
        title = (anchor.inner_text() or "").strip()
        if not href or not title or len(title) < MIN_TITLE_LEN:
            continue
        if href in seen:
            continue
        seen.add(href)
        results.append((href, title))
        if len(results) >= limit:
            break

    logger.info("Discovered %s articles for keyword=%r", len(results), keyword)
    return results


def _normalize_url(href: str, *, finance_only: bool = False) -> str | None:
    if not href:
        return None
    if href.startswith("/"):
        href = f"https://finance.yahoo.com{href}"
    if not href.startswith("http"):
        return None
    if finance_only and FINANCE_HOST not in href:
        return None
    lowered = href.lower()
    if any(block in lowered for block in ("javascript:", "mailto:", "/ads/", "/video/only")):
        return None
    return href.split("?")[0].split("#")[0]


def _clean_body(text: str) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    noise = "Oops, something went wrong Tip: Try a valid symbol"
    if noise in text:
        text = text.split(noise)[0].strip()
    return text


def extract_article_body(page: Page, url: str) -> str:
    """Open an article URL and return messy raw text."""
    page.goto(url, wait_until="domcontentloaded", timeout=60_000)
    page.wait_for_timeout(2_000)

    for selector in ("article", ".caas-body", '[data-test-locator="mega"]'):
        locator = page.locator(selector)
        if locator.count():
            text = _clean_body(locator.first.inner_text())
            if len(text) >= MIN_BODY_LEN:
                return text

    paragraphs = [
        p.inner_text().strip()
        for p in page.locator("p").all()
        if len(p.inner_text().strip()) > 40
    ]
    return _clean_body("\n\n".join(paragraphs[:20]))


def launch_browser(playwright: Playwright) -> Browser:
    """
    Launch headless Chromium with fallbacks.

    On Windows, Edge/Chrome are often already installed and more reliable than
    the downloaded Playwright browser bundle.
    """
    strategies: list[dict] = [
        {"headless": True},
        {"headless": True, "channel": "msedge"},
        {"headless": True, "channel": "chrome"},
    ]
    last_error: Exception | None = None
    for kwargs in strategies:
        try:
            browser = playwright.chromium.launch(**kwargs)
            logger.info("Launched browser with options=%s", kwargs)
            return browser
        except Exception as exc:
            last_error = exc
            logger.warning("Browser launch failed with %s: %s", kwargs, exc)

    raise RuntimeError(
        "Could not launch a headless browser. Fix by running:\n"
        "  python -m playwright install chromium\n"
        "Or install Microsoft Edge / Google Chrome and retry."
    ) from last_error


def _scrape_keyword_with_browser(
    browser: Browser, keyword: str, limit: int
) -> list[RawArticle]:
    articles: list[RawArticle] = []
    context = browser.new_context(user_agent=USER_AGENT, locale="en-US")
    page = context.new_page()

    try:
        links = discover_article_links(page, keyword, limit=limit)
        for url, title in links:
            try:
                raw_text = extract_article_body(page, url)
                if len(raw_text) < MIN_BODY_LEN:
                    logger.warning("Skipping short body: %s", url)
                    continue
                articles.append(
                    RawArticle(keyword=keyword, title=title, url=url, raw_text=raw_text)
                )
            except Exception as exc:
                logger.warning("Failed to scrape %s: %s", url, exc)
    finally:
        context.close()

    return articles


def scrape_keyword(
    keyword: str,
    limit: int = 10,
    *,
    browser: Browser | None = None,
) -> list[RawArticle]:
    """Scrape up to `limit` articles for a single keyword."""
    if browser is not None:
        return _scrape_keyword_with_browser(browser, keyword, limit)

    with sync_playwright() as playwright:
        browser = launch_browser(playwright)
        return _scrape_keyword_with_browser(browser, keyword, limit)


def scrape_keywords(
    keywords: list[str],
    limit_per_keyword: int = 10,
) -> list[RawArticle]:
    """Scrape articles for multiple keywords using one browser session."""
    if not keywords:
        return []

    all_articles: list[RawArticle] = []
    with sync_playwright() as playwright:
        browser = launch_browser(playwright)
        for keyword in keywords:
            batch = _scrape_keyword_with_browser(browser, keyword, limit_per_keyword)
            all_articles.extend(batch)

    logger.info("Scraped %s total articles for keywords=%s", len(all_articles), keywords)
    return all_articles
