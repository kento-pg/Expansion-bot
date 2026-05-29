"""
IDX Indonesia stock data: yfinance (.JK suffix) + IDX.co.id scraper.
"""
from __future__ import annotations

import re
import time

import requests
import yfinance as yf
from bs4 import BeautifulSoup

import config
from src.data import cache

_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/124.0.0.0 Safari/537.36",
    "Accept": "application/json, text/html, */*;q=0.8",
    "Accept-Language": "id-ID,id;q=0.9,en-US;q=0.8",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
    "Referer": "https://www.idx.co.id/",
    "Origin": "https://www.idx.co.id",
    "X-Requested-With": "XMLHttpRequest",
}

# IDX alternative API endpoints (fallback chain)
_IDX_STOCK_SUMMARY_URLS = [
    "https://www.idx.co.id/primary/StockData/GetIndexStockData",
    "https://www.idx.co.id/umum/GetStockData",
]


# ── Helpers ───────────────────────────────────────────────────────────────────

def _jk(ticker: str) -> str:
    """Ensure ticker has .JK suffix."""
    t = ticker.upper().strip()
    return t if t.endswith(".JK") else f"{t}.JK"


def _safe_float(v) -> float | None:
    try:
        f = float(v)
        import math
        return None if math.isnan(f) or math.isinf(f) else f
    except (TypeError, ValueError):
        return None


# ── yfinance (primary) ────────────────────────────────────────────────────────

def get_info(ticker: str) -> dict:
    key = f"yf_id_info_{ticker}"
    cached = cache.get(key)
    if cached:
        return cached
    data = yf.Ticker(_jk(ticker)).info or {}
    cache.set(key, data)
    return data


def get_financials(ticker: str) -> dict:
    key = f"yf_id_fin_{ticker}"
    cached = cache.get(key)
    if cached:
        return cached
    t = yf.Ticker(_jk(ticker))

    def _df(df):
        if df is None or df.empty:
            return {}
        return {
            str(col): {str(idx): _safe_float(v) for idx, v in df[col].items()}
            for col in df.columns
        }

    result = {
        "income_stmt":    _df(t.income_stmt),
        "balance_sheet":  _df(t.balance_sheet),
        "cashflow":       _df(t.cashflow),
        "quarterly_income": _df(t.quarterly_income_stmt),
    }
    cache.set(key, result)
    return result


# ── IDX.co.id scraper ─────────────────────────────────────────────────────────

def get_idx_stock_list() -> list[dict]:
    """Fetch full stock list from IDX."""
    key = "idx_stock_list"
    cached = cache.get(key)
    if cached:
        return cached

    stocks = []
    try:
        # IDX paginated stock data endpoint
        url = f"{config.IDX_BASE_URL}/umum/GetStockData"
        params = {
            "start": 0,
            "length": 9999,
            "draw": 1,
            "search[value]": "",
            "search[regex]": "false",
        }
        r = requests.get(url, params=params, headers=_HEADERS,
                         timeout=config.REQUEST_TIMEOUT)
        r.raise_for_status()
        data = r.json()
        stocks = data.get("data", [])
    except Exception:
        # Fallback: try the newer IDX API
        stocks = _idx_stock_list_v2()

    cache.set(key, stocks)
    return stocks


def _idx_stock_list_v2() -> list[dict]:
    """Fallback stock list from IDX newer endpoint."""
    try:
        url = f"{config.IDX_API_URL}/ListedCompany/GetStockList"
        params = {"language": "id", "start": 0, "length": 9999}
        r = requests.get(url, params=params, headers=_HEADERS,
                         timeout=config.REQUEST_TIMEOUT)
        r.raise_for_status()
        data = r.json()
        return data.get("data", data if isinstance(data, list) else [])
    except Exception as e:
        print(f"[IDX] Stock list fallback failed: {e}")
        return []


def _idx_session() -> requests.Session:
    """Create a session that mimics a real browser visit to IDX."""
    s = requests.Session()
    s.headers.update(_HEADERS)
    try:
        # Warm up session with a real page visit to get cookies
        s.get("https://www.idx.co.id/id/data-pasar/data-saham/daftar-saham/",
              timeout=config.REQUEST_TIMEOUT)
    except Exception:
        pass
    return s


def _idx_get(url: str, params: dict | None = None,
             fallbacks: list[str] | None = None) -> dict | list | None:
    """GET an IDX endpoint, trying fallback URLs on 403/error."""
    urls = [url] + (fallbacks or [])
    for u in urls:
        try:
            r = _idx_session().get(u, params=params, timeout=config.REQUEST_TIMEOUT)
            if r.status_code == 403:
                continue
            r.raise_for_status()
            return r.json()
        except Exception:
            continue
    return None


def get_idx_company_profile(ticker: str) -> dict:
    """Fetch company profile from IDX."""
    key = f"idx_profile_{ticker}"
    cached = cache.get(key)
    if cached:
        return cached

    code = ticker.upper().replace(".JK", "")
    result = {}
    data = _idx_get(
        f"{config.IDX_API_URL}/ListedCompany/GetCompanyProfiles",
        params={"idxCode": code, "language": "id"},
        fallbacks=[
            f"https://www.idx.co.id/api/RINB/GetCompanyProfile?idxCode={code}",
            f"https://www.idx.co.id/umum/GetCompanyProfiles?idxCode={code}",
        ],
    )
    if isinstance(data, list) and data:
        result = data[0]
    elif isinstance(data, dict):
        result = data

    cache.set(key, result)
    return result


def get_idx_financial_summary(ticker: str) -> dict:
    """Fetch trading/financial summary from IDX."""
    key = f"idx_fin_summary_{ticker}"
    cached = cache.get(key)
    if cached:
        return cached

    code = ticker.upper().replace(".JK", "")
    data = _idx_get(
        f"{config.IDX_API_URL}/TradingSummary/GetStockSummary",
        params={"idxCode": code, "language": "id"},
        fallbacks=[
            f"https://www.idx.co.id/umum/GetStockSummary?idxCode={code}",
        ],
    )
    result = data if isinstance(data, dict) else {}
    cache.set(key, result)
    return result


def get_idx_corporate_actions(ticker: str) -> list[dict]:
    """Fetch corporate action history from IDX."""
    key = f"idx_corp_action_{ticker}"
    cached = cache.get(key)
    if cached:
        return cached

    code = ticker.upper().replace(".JK", "")
    data = _idx_get(
        f"{config.IDX_API_URL}/ListedCompany/GetCorpAction",
        params={"idxCode": code, "language": "id", "start": 0, "length": 50},
        fallbacks=[
            f"https://www.idx.co.id/umum/GetCorpAction?idxCode={code}",
        ],
    )
    result = []
    if isinstance(data, list):
        result = data
    elif isinstance(data, dict):
        result = data.get("data", [])

    cache.set(key, result)
    return result


def get_idx_announcements(ticker: str, limit: int = 20) -> list[dict]:
    """Fetch latest company announcements from IDX."""
    key = f"idx_announce_{ticker}"
    cached = cache.get(key)
    if cached:
        return cached

    code = ticker.upper().replace(".JK", "")
    data = _idx_get(
        f"{config.IDX_API_URL}/NewsAnnouncement/ResultAnnounce",
        params={"idxCode": code, "language": "id", "indexFrom": 0, "pageSize": limit},
    )
    result = []
    if isinstance(data, list):
        result = data
    elif isinstance(data, dict):
        result = data.get("results", [])

    cache.set(key, result)
    return result


def scrape_idx_financial_report(ticker: str) -> dict:
    """
    Scrape financial report page for the ticker from IDX website.
    Returns a dict with available financial data points.
    """
    key = f"idx_scraped_{ticker}"
    cached = cache.get(key)
    if cached:
        return cached

    code = ticker.upper().replace(".JK", "")
    result = {}
    try:
        url = f"{config.IDX_BASE_URL}/id/data-pasar/laporan-keuangan-dan-tahunan"
        params = {"idxCode": code}
        r = requests.get(url, params=params, headers=_HEADERS,
                         timeout=config.REQUEST_TIMEOUT)
        soup = BeautifulSoup(r.text, "lxml")

        # Extract key financial numbers from structured tables
        tables = soup.find_all("table")
        for table in tables:
            rows = table.find_all("tr")
            for row in rows:
                cells = [c.get_text(strip=True) for c in row.find_all(["td", "th"])]
                if len(cells) >= 2 and cells[0]:
                    result[cells[0]] = cells[1]

        # Extract from script tags (JSON data embedded in page)
        for script in soup.find_all("script"):
            text = script.string or ""
            if "financialData" in text or "stockData" in text:
                match = re.search(r'"financialData"\s*:\s*(\{[^}]+\})', text)
                if match:
                    import json
                    try:
                        result.update(json.loads(match.group(1)))
                    except Exception:
                        pass

    except Exception as e:
        print(f"[IDX] Scrape {ticker}: {e}")

    cache.set(key, result)
    return result


# ── Combined loader ───────────────────────────────────────────────────────────

def load(ticker: str) -> dict:
    """Load full data bundle for an IDX ticker."""
    info         = get_info(ticker)
    financials   = get_financials(ticker)
    profile      = get_idx_company_profile(ticker)
    summary      = get_idx_financial_summary(ticker)
    corp_actions = get_idx_corporate_actions(ticker)

    # Sector peers from yfinance info
    sector = info.get("sector", "")
    industry = info.get("industry", "")

    return {
        "ticker":       _jk(ticker),
        "code":         ticker.upper().replace(".JK", ""),
        "market":       "IDX",
        "info":         info,
        "profile":      profile,
        "summary":      summary,
        "financials":   financials,
        "income":       [],   # populated from yfinance financials
        "balance":      [],
        "cashflow":     [],
        "corp_actions": corp_actions,
        "sector":       sector,
        "industry":     industry,
    }
