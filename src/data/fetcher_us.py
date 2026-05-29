"""
US stock data: yfinance (primary) + Financial Modeling Prep (supplement).
"""
from __future__ import annotations

import requests
import yfinance as yf

import config
from src.data import cache


# ── yfinance ─────────────────────────────────────────────────────────────────

def get_info(ticker: str) -> dict:
    key = f"yf_info_{ticker}"
    cached = cache.get(key)
    if cached:
        return cached
    data = yf.Ticker(ticker).info or {}
    cache.set(key, data)
    return data


def get_financials(ticker: str) -> dict:
    """Returns income_stmt, balance_sheet, cashflow as dict of DataFrames→dict."""
    key = f"yf_financials_{ticker}"
    cached = cache.get(key)
    if cached:
        return cached

    t = yf.Ticker(ticker)
    result = {
        "income_stmt":    _df_to_dict(t.income_stmt),
        "balance_sheet":  _df_to_dict(t.balance_sheet),
        "cashflow":       _df_to_dict(t.cashflow),
        "quarterly_income": _df_to_dict(t.quarterly_income_stmt),
    }
    cache.set(key, result)
    return result


def get_price_history(ticker: str, period: str = "5y") -> list[dict]:
    key = f"yf_price_{ticker}_{period}"
    cached = cache.get(key)
    if cached:
        return cached
    hist = yf.Ticker(ticker).history(period=period)
    data = hist.reset_index().to_dict("records")
    # Convert Timestamp keys to string
    data = [{str(k): (v.isoformat() if hasattr(v, "isoformat") else v)
             for k, v in row.items()} for row in data]
    cache.set(key, data)
    return data


def _df_to_dict(df) -> dict:
    if df is None or df.empty:
        return {}
    return {
        str(col): {str(idx): (None if _isnan(v) else v)
                   for idx, v in df[col].items()}
        for col in df.columns
    }


def _isnan(v) -> bool:
    try:
        import math
        return math.isnan(float(v))
    except (TypeError, ValueError):
        return False


# ── Financial Modeling Prep ───────────────────────────────────────────────────

def _fmp(endpoint: str, params: dict | None = None) -> dict | list | None:
    if not config.FMP_API_KEY:
        return None
    url = f"{config.FMP_BASE_URL}{endpoint}"
    p = {"apikey": config.FMP_API_KEY, **(params or {})}
    key = f"fmp_{endpoint}_{sorted(p.items())}"
    cached = cache.get(key)
    if cached:
        return cached
    try:
        r = requests.get(url, params=p, timeout=config.REQUEST_TIMEOUT,
                         headers=config.REQUEST_HEADERS)
        r.raise_for_status()
        data = r.json()
        cache.set(key, data)
        return data
    except Exception as e:
        print(f"[FMP] {endpoint} error: {e}")
        return None


def get_fmp_profile(ticker: str) -> dict:
    data = _fmp(f"/profile/{ticker}")
    if data and isinstance(data, list):
        return data[0]
    return {}


def get_fmp_ratios(ticker: str) -> list[dict]:
    return _fmp(f"/ratios/{ticker}", {"limit": 5}) or []


def get_fmp_income(ticker: str, limit: int = 5) -> list[dict]:
    return _fmp(f"/income-statement/{ticker}", {"limit": limit}) or []


def get_fmp_balance(ticker: str, limit: int = 5) -> list[dict]:
    return _fmp(f"/balance-sheet-statement/{ticker}", {"limit": limit}) or []


def get_fmp_cashflow(ticker: str, limit: int = 5) -> list[dict]:
    return _fmp(f"/cash-flow-statement/{ticker}", {"limit": limit}) or []


def get_fmp_peers(ticker: str) -> list[str]:
    data = _fmp(f"/stock_peers", {"symbol": ticker})
    if data and isinstance(data, list) and data:
        return data[0].get("peersList", [])
    return []


def get_fmp_earnings_calendar(ticker: str) -> list[dict]:
    return _fmp(f"/historical/earning_calendar/{ticker}") or []


def get_fmp_dividends(ticker: str) -> list[dict]:
    return _fmp(f"/historical-price-full/stock_dividend/{ticker}") or []


# ── Combined loader ───────────────────────────────────────────────────────────

def load(ticker: str) -> dict:
    """Load full data bundle for a US ticker."""
    info       = get_info(ticker)
    financials = get_financials(ticker)
    profile    = get_fmp_profile(ticker)
    ratios     = get_fmp_ratios(ticker)
    income     = get_fmp_income(ticker)
    balance    = get_fmp_balance(ticker)
    cashflow   = get_fmp_cashflow(ticker)
    peers      = get_fmp_peers(ticker)

    return {
        "ticker":     ticker,
        "market":     "US",
        "info":       info,
        "profile":    profile,
        "ratios":     ratios,
        "income":     income,
        "balance":    balance,
        "cashflow":   cashflow,
        "financials": financials,
        "peers":      peers,
    }
