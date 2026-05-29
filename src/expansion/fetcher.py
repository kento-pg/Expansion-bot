"""
fetcher.py — Ingest M&A / expansion news from RSS feeds and FMP API.
"""
from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Any

import feedparser
import requests

from src.expansion.companies import PUBLIC_TICKERS, TRACKED_COMPANIES

# ── RSS feeds focused on M&A and big-tech moves ───────────────────────────────
RSS_FEEDS: list[dict] = [
    {"name": "techcrunch_ma",   "url": "https://techcrunch.com/tag/mergers-and-acquisitions/feed/"},
    {"name": "techcrunch_ai",   "url": "https://techcrunch.com/feed/"},
    {"name": "theverge",        "url": "https://www.theverge.com/rss/index.xml"},
    {"name": "cnbc_tech",       "url": "https://www.cnbc.com/id/19854910/device/rss/rss.html"},
    {"name": "financialjuice",  "url": "https://www.financialjuice.com/feed.ashx?xy=rss"},
    {"name": "ars_technica",    "url": "https://feeds.arstechnica.com/arstechnica/technology-lab"},
    {"name": "wired",           "url": "https://www.wired.com/feed/rss"},
    {"name": "venturebeat",     "url": "https://venturebeat.com/feed/"},
]

_HEADERS = {"User-Agent": "FundamentalBot/1.0 (+research)"}
_TIMEOUT  = 15


def _parse_date(entry: Any) -> datetime:
    for attr in ("published_parsed", "updated_parsed"):
        t = getattr(entry, attr, None)
        if t:
            try:
                return datetime(*t[:6], tzinfo=timezone.utc)
            except Exception:
                pass
    return datetime.now(timezone.utc)


def _fetch_rss(feed: dict, max_entries: int = 50) -> list[dict]:
    try:
        resp   = requests.get(feed["url"], headers=_HEADERS, timeout=_TIMEOUT)
        parsed = feedparser.parse(resp.text)
        articles = []
        for e in parsed.entries[:max_entries]:
            title   = getattr(e, "title", "").strip()
            summary = getattr(e, "summary", "").strip()
            url     = getattr(e, "link", "").strip()
            pub_dt  = _parse_date(e)
            articles.append({
                "title":     title,
                "summary":   summary[:500],
                "url":       url,
                "source":    feed["name"],
                "published": pub_dt.isoformat(),
            })
        return articles
    except Exception as e:
        print(f"[Expansion] RSS error {feed['name']}: {e}")
        return []


def fetch_rss_articles() -> list[dict]:
    """Fetch articles from all RSS feeds."""
    all_articles: list[dict] = []
    for feed in RSS_FEEDS:
        articles = _fetch_rss(feed)
        print(f"[Expansion] RSS {feed['name']}: +{len(articles)} articles")
        all_articles.extend(articles)
        time.sleep(0.3)
    return all_articles


def fetch_fmp_news(api_key: str, days_back: int = 7) -> list[dict]:
    """Fetch company-specific news from FMP for public tickers."""
    if not api_key:
        return []

    tickers_str = ",".join(PUBLIC_TICKERS)
    url = f"https://financialmodelingprep.com/api/v3/news?tickers={tickers_str}&limit=100&apikey={api_key}"
    try:
        resp = requests.get(url, headers=_HEADERS, timeout=_TIMEOUT)
        resp.raise_for_status()
        data = resp.json()
        articles = []
        for item in (data if isinstance(data, list) else []):
            articles.append({
                "title":     item.get("title", "").strip(),
                "summary":   item.get("text", "")[:500],
                "url":       item.get("url", ""),
                "source":    f"fmp_{item.get('site', 'unknown')}",
                "published": item.get("publishedDate", ""),
                "ticker":    item.get("symbol", ""),
            })
        print(f"[Expansion] FMP news: +{len(articles)} articles")
        return articles
    except Exception as e:
        print(f"[Expansion] FMP news error: {e}")
        return []


def fetch_fmp_mergers(api_key: str) -> list[dict]:
    """Fetch M&A RSS feed from FMP."""
    if not api_key:
        return []
    url = f"https://financialmodelingprep.com/api/v4/mergers-acquisitions-rss-feed?page=0&apikey={api_key}"
    try:
        resp = requests.get(url, headers=_HEADERS, timeout=_TIMEOUT)
        resp.raise_for_status()
        data = resp.json()
        articles = []
        for item in (data if isinstance(data, list) else []):
            articles.append({
                "title":     item.get("title", "").strip(),
                "summary":   item.get("description", "")[:500],
                "url":       item.get("link", ""),
                "source":    "fmp_ma",
                "published": item.get("date", ""),
            })
        print(f"[Expansion] FMP M&A feed: +{len(articles)} articles")
        return articles
    except Exception as e:
        print(f"[Expansion] FMP M&A error: {e}")
        return []


def fetch_all(api_key: str = "") -> list[dict]:
    articles = fetch_rss_articles()
    articles += fetch_fmp_news(api_key)
    articles += fetch_fmp_mergers(api_key)

    # Deduplicate by URL
    seen: set[str] = set()
    unique = []
    for a in articles:
        key = a.get("url", "") or a.get("title", "")
        if key and key not in seen:
            seen.add(key)
            unique.append(a)

    print(f"[Expansion] Total unique articles: {len(unique)}")
    return unique
