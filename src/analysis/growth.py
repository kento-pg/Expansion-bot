"""
Growth analysis: revenue, EPS, FCF CAGR (1yr, 3yr, 5yr) and earnings surprise.
"""
from __future__ import annotations
import math
from typing import Sequence


def _s(v) -> float | None:
    try:
        f = float(v)
        return None if math.isnan(f) or math.isinf(f) else f
    except (TypeError, ValueError):
        return None


def cagr(start: float, end: float, years: float) -> float | None:
    s, e, y = _s(start), _s(end), _s(years)
    if s and e and y and y > 0 and s > 0 and e > 0:
        return round(((e / s) ** (1 / y) - 1) * 100, 2)
    return None


def yoy_growth(current: float, prior: float) -> float | None:
    c, p = _s(current), _s(prior)
    if c is not None and p and p > 0:
        return round((c - p) / abs(p) * 100, 2)
    return None


def _extract_series(income_list: list[dict], field: str) -> list[float]:
    """Extract sorted (oldest→newest) series of a field from FMP income statements."""
    values = []
    for row in reversed(income_list):   # FMP returns newest first
        v = _s(row.get(field))
        if v is not None:
            values.append(v)
    return values


def compute(data: dict) -> dict:
    info   = data.get("info", {})
    income = data.get("income", [])
    ratios = data.get("ratios", [{}])
    r0     = ratios[0] if ratios else {}

    rev_series = _extract_series(income, "revenue")
    eps_series = _extract_series(income, "eps")
    fcf_series = _extract_series(income, "freeCashFlow")

    def _cagr_from_series(series: list[float], n: int) -> float | None:
        if len(series) >= n + 1:
            return cagr(series[-(n+1)], series[-1], n)
        return None

    # YoY from yfinance info (percent, already computed)
    rev_growth_yoy  = _s(info.get("revenueGrowth"))
    eps_growth_yoy  = _s(info.get("earningsGrowth"))

    if rev_growth_yoy and abs(rev_growth_yoy) < 2:
        rev_growth_yoy = round(rev_growth_yoy * 100, 2)
    if eps_growth_yoy and abs(eps_growth_yoy) < 2:
        eps_growth_yoy = round(eps_growth_yoy * 100, 2)

    # FMP series CAGRs
    rev_cagr_3 = _cagr_from_series(rev_series, 3) or _s(r0.get("revenueGrowth3Years"))
    rev_cagr_5 = _cagr_from_series(rev_series, 5) or _s(r0.get("revenueGrowth5Years"))
    eps_cagr_3 = _cagr_from_series(eps_series, 3) or _s(r0.get("eps3years"))
    eps_cagr_5 = _cagr_from_series(eps_series, 5) or _s(r0.get("eps5years"))
    fcf_cagr_3 = _cagr_from_series(fcf_series, 3)
    fcf_cagr_5 = _cagr_from_series(fcf_series, 5)

    # Earnings surprise (latest actual vs estimate)
    eps_actual   = _s(info.get("trailingEps"))
    eps_estimate = _s(info.get("forwardEps"))
    surprise_pct = yoy_growth(eps_actual, eps_estimate) if eps_actual and eps_estimate else None

    return {
        "revenue_growth_yoy_pct":  rev_growth_yoy,
        "revenue_cagr_3yr_pct":    rev_cagr_3,
        "revenue_cagr_5yr_pct":    rev_cagr_5,
        "eps_growth_yoy_pct":      eps_growth_yoy,
        "eps_cagr_3yr_pct":        eps_cagr_3,
        "eps_cagr_5yr_pct":        eps_cagr_5,
        "fcf_cagr_3yr_pct":        fcf_cagr_3,
        "fcf_cagr_5yr_pct":        fcf_cagr_5,
        "earnings_surprise_pct":   surprise_pct,
    }
