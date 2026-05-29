"""
Solvency & Liquidity: current ratio, quick ratio, D/E, interest coverage, Altman Z-Score.
"""
from __future__ import annotations
import math

import config


def _s(v) -> float | None:
    try:
        f = float(v)
        return None if math.isnan(f) or math.isinf(f) else f
    except (TypeError, ValueError):
        return None


def current_ratio(current_assets: float, current_liabilities: float) -> float | None:
    ca, cl = _s(current_assets), _s(current_liabilities)
    if ca and cl and cl > 0:
        return round(ca / cl, 2)
    return None


def quick_ratio(cash: float, receivables: float, current_liabilities: float) -> float | None:
    c, r, cl = _s(cash), _s(receivables), _s(current_liabilities)
    if c is not None and r is not None and cl and cl > 0:
        return round((c + r) / cl, 2)
    return None


def cash_ratio(cash: float, current_liabilities: float) -> float | None:
    c, cl = _s(cash), _s(current_liabilities)
    if c is not None and cl and cl > 0:
        return round(c / cl, 2)
    return None


def debt_to_equity(total_debt: float, total_equity: float) -> float | None:
    d, e = _s(total_debt), _s(total_equity)
    if d is not None and e and e > 0:
        return round(d / e, 2)
    return None


def debt_to_ebitda(total_debt: float, ebitda: float) -> float | None:
    d, e = _s(total_debt), _s(ebitda)
    if d is not None and e and e > 0:
        return round(d / e, 2)
    return None


def interest_coverage(ebit: float, interest_expense: float) -> float | None:
    e, i = _s(ebit), _s(interest_expense)
    if e is not None and i and i > 0:
        return round(e / i, 2)
    return None


def altman_z_score(
    working_capital: float,
    retained_earnings: float,
    ebit: float,
    market_cap: float,
    total_liabilities: float,
    revenue: float,
    total_assets: float,
) -> dict:
    """
    Altman Z-Score for public companies:
      Z = 1.2*X1 + 1.4*X2 + 3.3*X3 + 0.6*X4 + 1.0*X5
    """
    vals = [_s(v) for v in (working_capital, retained_earnings, ebit,
                             market_cap, total_liabilities, revenue, total_assets)]
    if any(v is None for v in vals) or vals[6] == 0:
        return {"z_score": None, "zone": "unknown"}

    wc, re_, eb, mc, tl, rev, ta = vals

    x1 = wc   / ta
    x2 = re_  / ta
    x3 = eb   / ta
    x4 = mc   / tl if tl > 0 else 0
    x5 = rev  / ta

    z = 1.2*x1 + 1.4*x2 + 3.3*x3 + 0.6*x4 + 1.0*x5

    if z > config.ALTMAN_SAFE_ZONE:
        zone = "safe"
    elif z > config.ALTMAN_DISTRESS_ZONE:
        zone = "grey"
    else:
        zone = "distress"

    return {"z_score": round(z, 2), "zone": zone}


def compute(data: dict) -> dict:
    info   = data.get("info", {})
    ratios = data.get("ratios", [{}])
    r0     = ratios[0] if ratios else {}
    bal    = data.get("balance", [{}])
    b0     = bal[0] if bal else {}

    ca   = _s(info.get("totalCurrentAssets")  or b0.get("totalCurrentAssets"))
    cl   = _s(info.get("totalCurrentLiabilities") or b0.get("totalCurrentLiabilities"))
    cash = _s(info.get("cash") or b0.get("cashAndCashEquivalents"))
    rec  = _s(b0.get("netReceivables"))
    td   = _s(info.get("totalDebt") or b0.get("totalDebt"))
    eq   = _s(info.get("bookValue"))
    ebit = _s(info.get("ebit") or info.get("operatingIncome"))
    ebitda = _s(info.get("ebitda"))
    int_exp = _s(b0.get("interestExpense") or r0.get("interestExpense"))
    ta   = _s(info.get("totalAssets") or b0.get("totalAssets"))
    tl   = _s(b0.get("totalLiabilities"))
    rev  = _s(info.get("totalRevenue"))
    mc   = _s(info.get("marketCap"))
    re_  = _s(b0.get("retainedEarnings"))

    # Working capital
    wc = (ca - cl) if (ca is not None and cl is not None) else None

    # Altman Z
    z_result = {}
    if all(v is not None for v in [wc, re_, ebit, mc, tl, rev, ta]) and ta and ta > 0:
        z_result = altman_z_score(wc, re_, ebit, mc, tl, rev, ta)

    cr_val  = _s(r0.get("currentRatio")) or current_ratio(ca, cl)
    qr_val  = _s(r0.get("quickRatio"))   or quick_ratio(cash, rec or 0, cl)
    de_val  = _s(r0.get("debtEquityRatio")) or debt_to_equity(td, eq * ta if eq and ta else None)

    return {
        "current_ratio":      cr_val,
        "quick_ratio":        qr_val,
        "cash_ratio":         cash_ratio(cash, cl),
        "debt_to_equity":     de_val,
        "debt_to_ebitda":     debt_to_ebitda(td, ebitda),
        "interest_coverage":  interest_coverage(ebit, int_exp),
        "altman_z_score":     z_result.get("z_score"),
        "altman_zone":        z_result.get("zone", "unknown"),
        "total_debt":         td,
        "working_capital":    wc,
    }
