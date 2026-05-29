"""
Valuation ratios: P/E, P/B, P/S, EV/EBITDA, EV/FCF, PEG, Graham Number, simple DCF.
"""
from __future__ import annotations
import math


def _safe(v) -> float | None:
    try:
        f = float(v)
        return None if math.isnan(f) or math.isinf(f) else f
    except (TypeError, ValueError):
        return None


def pe_ratio(price: float, eps: float) -> float | None:
    p, e = _safe(price), _safe(eps)
    if p and e and e > 0:
        return round(p / e, 2)
    return None


def pb_ratio(price: float, book_per_share: float) -> float | None:
    p, b = _safe(price), _safe(book_per_share)
    if p and b and b > 0:
        return round(p / b, 2)
    return None


def ps_ratio(market_cap: float, revenue: float) -> float | None:
    mc, r = _safe(market_cap), _safe(revenue)
    if mc and r and r > 0:
        return round(mc / r, 2)
    return None


def ev_ebitda(enterprise_value: float, ebitda: float) -> float | None:
    ev, e = _safe(enterprise_value), _safe(ebitda)
    if ev and e and e > 0:
        return round(ev / e, 2)
    return None


def ev_fcf(enterprise_value: float, free_cash_flow: float) -> float | None:
    ev, f = _safe(enterprise_value), _safe(free_cash_flow)
    if ev and f and f > 0:
        return round(ev / f, 2)
    return None


def peg_ratio(pe: float, eps_growth_pct: float) -> float | None:
    p, g = _safe(pe), _safe(eps_growth_pct)
    if p and g and g > 0:
        return round(p / g, 2)
    return None


def graham_number(eps: float, book_per_share: float) -> float | None:
    """Graham intrinsic value = sqrt(22.5 × EPS × BVPS)."""
    e, b = _safe(eps), _safe(book_per_share)
    if e and b and e > 0 and b > 0:
        return round(math.sqrt(22.5 * e * b), 2)
    return None


def dcf_simple(fcf: float, growth_rate: float, discount_rate: float,
               terminal_growth: float = 0.025, years: int = 10) -> float | None:
    """
    Simple 2-stage DCF.
    Returns estimated intrinsic value per share if shares_outstanding provided,
    else total enterprise value estimate.
    """
    f, g, d = _safe(fcf), _safe(growth_rate), _safe(discount_rate)
    if not (f and g is not None and d and d > 0):
        return None
    if d <= terminal_growth:
        return None

    pv = 0.0
    cf = f
    for i in range(1, years + 1):
        cf *= (1 + g)
        pv += cf / (1 + d) ** i

    # Terminal value (Gordon Growth)
    terminal_cf = cf * (1 + terminal_growth)
    terminal_value = terminal_cf / (d - terminal_growth)
    pv += terminal_value / (1 + d) ** years

    return round(pv, 2)


def upside_downside(current_price: float, intrinsic_value: float) -> float | None:
    p, iv = _safe(current_price), _safe(intrinsic_value)
    if p and iv and p > 0:
        return round((iv - p) / p * 100, 2)
    return None


def compute(data: dict) -> dict:
    """Compute all valuation metrics from a data bundle."""
    info    = data.get("info", {})
    ratios  = data.get("ratios", [{}])
    r0      = ratios[0] if ratios else {}

    price        = _safe(info.get("currentPrice") or info.get("regularMarketPrice"))
    eps          = _safe(info.get("trailingEps") or r0.get("eps"))
    eps_fwd      = _safe(info.get("forwardEps"))
    book_ps      = _safe(info.get("bookValue") or r0.get("bookValuePerShare"))
    market_cap   = _safe(info.get("marketCap"))
    revenue      = _safe(info.get("totalRevenue") or r0.get("revenue"))
    ev           = _safe(info.get("enterpriseValue"))
    ebitda       = _safe(info.get("ebitda") or r0.get("ebitda"))
    fcf          = _safe(info.get("freeCashflow") or r0.get("freeCashFlowPerShare"))
    eps_growth   = _safe(info.get("earningsGrowth") or r0.get("eps5years"))
    pe           = pe_ratio(price, eps) if price and eps else _safe(info.get("trailingPE"))

    graham = graham_number(eps, book_ps) if eps and book_ps else None
    upside = upside_downside(price, graham) if price and graham else None

    return {
        "pe_trailing":   pe,
        "pe_forward":    pe_ratio(price, eps_fwd) if price and eps_fwd else _safe(info.get("forwardPE")),
        "pb":            pb_ratio(price, book_ps) if price and book_ps else _safe(info.get("priceToBook")),
        "ps":            ps_ratio(market_cap, revenue) if market_cap and revenue else _safe(info.get("priceToSalesTrailing12Months")),
        "ev_ebitda":     ev_ebitda(ev, ebitda) if ev and ebitda else _safe(info.get("enterpriseToEbitda")),
        "ev_revenue":    _safe(info.get("enterpriseToRevenue")),
        "peg":           peg_ratio(pe, (eps_growth or 0) * 100) if pe and eps_growth else None,
        "graham_number": graham,
        "upside_to_graham_pct": upside,
        "market_cap":    market_cap,
    }
