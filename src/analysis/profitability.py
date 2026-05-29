"""
Profitability: ROE, ROA, ROIC, margins, asset turnover.
"""
from __future__ import annotations
import math


def _s(v) -> float | None:
    try:
        f = float(v)
        return None if math.isnan(f) or math.isinf(f) else f
    except (TypeError, ValueError):
        return None


def gross_margin(revenue: float, cogs: float) -> float | None:
    r, c = _s(revenue), _s(cogs)
    if r and c and r > 0:
        return round((r - c) / r * 100, 2)
    return None


def operating_margin(operating_income: float, revenue: float) -> float | None:
    o, r = _s(operating_income), _s(revenue)
    if o is not None and r and r > 0:
        return round(o / r * 100, 2)
    return None


def net_margin(net_income: float, revenue: float) -> float | None:
    n, r = _s(net_income), _s(revenue)
    if n is not None and r and r > 0:
        return round(n / r * 100, 2)
    return None


def roe(net_income: float, avg_equity: float) -> float | None:
    n, e = _s(net_income), _s(avg_equity)
    if n is not None and e and e > 0:
        return round(n / e * 100, 2)
    return None


def roa(net_income: float, avg_assets: float) -> float | None:
    n, a = _s(net_income), _s(avg_assets)
    if n is not None and a and a > 0:
        return round(n / a * 100, 2)
    return None


def roic(nopat: float, invested_capital: float) -> float | None:
    """ROIC = NOPAT / (Total Equity + Total Debt - Cash)."""
    n, ic = _s(nopat), _s(invested_capital)
    if n is not None and ic and ic > 0:
        return round(n / ic * 100, 2)
    return None


def asset_turnover(revenue: float, avg_assets: float) -> float | None:
    r, a = _s(revenue), _s(avg_assets)
    if r and a and a > 0:
        return round(r / a, 2)
    return None


def fcf_margin(fcf: float, revenue: float) -> float | None:
    f, r = _s(fcf), _s(revenue)
    if f is not None and r and r > 0:
        return round(f / r * 100, 2)
    return None


def compute(data: dict) -> dict:
    info   = data.get("info", {})
    ratios = data.get("ratios", [{}])
    r0     = ratios[0] if ratios else {}

    revenue   = _s(info.get("totalRevenue"))
    net_inc   = _s(info.get("netIncomeToCommon"))
    gross_p   = _s(info.get("grossProfits"))
    op_inc    = _s(info.get("operatingIncome") or info.get("ebit"))
    eq        = _s(info.get("bookValue"))
    assets    = _s(info.get("totalAssets"))
    fcf       = _s(info.get("freeCashflow"))

    # From FMP ratios
    gm  = _s(r0.get("grossProfitMargin")) or (gross_margin(revenue, revenue - gross_p) if revenue and gross_p else None)
    om  = _s(r0.get("operatingProfitMargin")) or operating_margin(op_inc, revenue)
    nm  = _s(r0.get("netProfitMargin")) or net_margin(net_inc, revenue)
    roe_ = _s(r0.get("returnOnEquity")) or _s(info.get("returnOnEquity"))
    roa_ = _s(r0.get("returnOnAssets")) or _s(info.get("returnOnAssets"))

    if roe_ and abs(roe_) < 2:    # FMP returns as decimal
        roe_ = round(roe_ * 100, 2)
    if roa_ and abs(roa_) < 2:
        roa_ = round(roa_ * 100, 2)
    if gm and abs(gm) < 2:
        gm = round(gm * 100, 2)
    if om and abs(om) < 2:
        om = round(om * 100, 2)
    if nm and abs(nm) < 2:
        nm = round(nm * 100, 2)

    return {
        "gross_margin_pct":     gm,
        "operating_margin_pct": om,
        "net_margin_pct":       nm,
        "fcf_margin_pct":       fcf_margin(fcf, revenue),
        "roe_pct":              roe_,
        "roa_pct":              roa_,
        "roic_pct":             _s(r0.get("returnOnCapitalEmployed")),
        "asset_turnover":       asset_turnover(revenue, assets),
    }
