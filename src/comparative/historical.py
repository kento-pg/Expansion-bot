"""
Historical benchmarking: compare current metrics vs own 5yr average
and vs index (S&P 500 for US, IHSG for IDX).
"""
from __future__ import annotations
import math

import yfinance as yf

from src.data import cache


def _s(v) -> float | None:
    try:
        f = float(v)
        return None if math.isnan(f) or math.isinf(f) else f
    except (TypeError, ValueError):
        return None


def vs_own_history(current_metrics: dict, historical_ratios: list[dict]) -> dict:
    """
    Compare current metrics vs own 5yr average from FMP historical ratios.
    historical_ratios: list of annual ratio dicts (FMP /ratios/{ticker}?limit=5).
    """
    if not historical_ratios:
        return {}

    fields = ["peRatio", "priceToBookRatio", "priceToSalesRatio",
              "returnOnEquity", "returnOnAssets", "netProfitMargin",
              "currentRatio", "debtEquityRatio"]

    result = {}
    for field in fields:
        hist_vals = [_s(r.get(field)) for r in historical_ratios]
        hist_vals = [v for v in hist_vals if v is not None]
        if not hist_vals:
            continue
        avg = sum(hist_vals) / len(hist_vals)
        std = math.sqrt(sum((v - avg) ** 2 for v in hist_vals) / len(hist_vals))
        result[field] = {
            "hist_avg":    round(avg, 3),
            "hist_std":    round(std, 3),
            "hist_min":    round(min(hist_vals), 3),
            "hist_max":    round(max(hist_vals), 3),
            "years":       len(hist_vals),
        }

    return result


def _get_index_return(index_ticker: str, period: str = "1y") -> float | None:
    """Fetch total return of an index over a period."""
    key = f"index_return_{index_ticker}_{period}"
    cached = cache.get(key)
    if cached is not None:
        return cached
    try:
        hist = yf.Ticker(index_ticker).history(period=period)
        if hist.empty:
            return None
        ret = (hist["Close"].iloc[-1] / hist["Close"].iloc[0] - 1) * 100
        result = round(float(ret), 2)
        cache.set(key, result)
        return result
    except Exception:
        return None


def _get_stock_return(ticker: str, period: str = "1y") -> float | None:
    """Fetch total return of a stock over a period."""
    key = f"stock_return_{ticker}_{period}"
    cached = cache.get(key)
    if cached is not None:
        return cached
    try:
        hist = yf.Ticker(ticker).history(period=period)
        if hist.empty:
            return None
        ret = (hist["Close"].iloc[-1] / hist["Close"].iloc[0] - 1) * 100
        result = round(float(ret), 2)
        cache.set(key, result)
        return result
    except Exception:
        return None


def vs_index(ticker: str, market: str = "US") -> dict:
    """Compare stock returns vs benchmark index."""
    index_map = {
        "US":  {"1y": "^GSPC", "3y": "^GSPC", "5y": "^GSPC"},
        "IDX": {"1y": "^JKSE", "3y": "^JKSE", "5y": "^JKSE"},
    }
    indices = index_map.get(market, index_map["US"])
    jk = f"{ticker}.JK" if market == "IDX" and not ticker.endswith(".JK") else ticker

    result = {}
    for period in ["1y", "3y", "5y"]:
        idx_ret   = _get_index_return(indices[period], period)
        stock_ret = _get_stock_return(jk, period)
        alpha     = round(stock_ret - idx_ret, 2) if stock_ret is not None and idx_ret is not None else None
        result[period] = {
            "stock_return_pct": stock_ret,
            "index_return_pct": idx_ret,
            "alpha_pct":        alpha,
        }

    return result


def compute(data: dict) -> dict:
    ticker  = data.get("ticker", "")
    market  = data.get("market", "US")
    ratios  = data.get("ratios", [])

    return {
        "vs_own_history": vs_own_history({}, ratios),
        "vs_index":       vs_index(ticker, market),
    }
