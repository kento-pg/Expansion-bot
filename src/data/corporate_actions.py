"""
Corporate action calendar: dividends, splits, rights issue.
Supports US (yfinance + FMP) and IDX (yfinance + IDX scraper).
"""
from __future__ import annotations

import yfinance as yf

from src.data import cache
from src.data import fetcher_id


def get_dividends(ticker: str, market: str = "US") -> list[dict]:
    """Return dividend history as list of {date, amount}."""
    key = f"div_{market}_{ticker}"
    cached = cache.get(key)
    if cached:
        return cached

    jk_ticker = f"{ticker}.JK" if market == "IDX" and not ticker.endswith(".JK") else ticker
    try:
        divs = yf.Ticker(jk_ticker).dividends
        result = [
            {"date": str(d.date()), "amount": float(v)}
            for d, v in divs.items()
        ]
    except Exception:
        result = []

    cache.set(key, result)
    return result


def get_splits(ticker: str, market: str = "US") -> list[dict]:
    """Return stock split history as list of {date, ratio}."""
    key = f"split_{market}_{ticker}"
    cached = cache.get(key)
    if cached:
        return cached

    jk_ticker = f"{ticker}.JK" if market == "IDX" and not ticker.endswith(".JK") else ticker
    try:
        splits = yf.Ticker(jk_ticker).splits
        result = [
            {"date": str(d.date()), "ratio": float(v)}
            for d, v in splits.items()
        ]
    except Exception:
        result = []

    cache.set(key, result)
    return result


def get_calendar(ticker: str, market: str = "US") -> dict:
    """Return earnings/dividend calendar."""
    key = f"cal_{market}_{ticker}"
    cached = cache.get(key)
    if cached:
        return cached

    jk_ticker = f"{ticker}.JK" if market == "IDX" and not ticker.endswith(".JK") else ticker
    try:
        cal = yf.Ticker(jk_ticker).calendar
        result = cal.to_dict() if cal is not None and not cal.empty else {}
    except Exception:
        result = {}

    cache.set(key, result)
    return result


def get_idx_corporate_actions(ticker: str) -> list[dict]:
    """IDX-specific corporate actions (rights issue, bonus share, etc.)."""
    return fetcher_id.get_idx_corporate_actions(ticker)


def get_all(ticker: str, market: str = "US") -> dict:
    """Full corporate action bundle for a ticker."""
    result = {
        "ticker":    ticker,
        "market":    market,
        "dividends": get_dividends(ticker, market),
        "splits":    get_splits(ticker, market),
        "calendar":  get_calendar(ticker, market),
    }
    if market == "IDX":
        result["idx_actions"] = get_idx_corporate_actions(ticker)
    return result
