"""
Qualitative analysis — the layer that pure numbers miss:
  1. Management quality  — insider alignment, analyst consensus, institutional backing
  2. Moat indicators     — gross margin level + trend (pricing power), ROIC consistency
  3. Earnings quality    — FCF/NI conversion, OCF/NI accrual check, revenue consistency
"""
from __future__ import annotations

import math
import statistics


def _s(v) -> float | None:
    try:
        f = float(v)
        return None if math.isnan(f) or math.isinf(f) else f
    except (TypeError, ValueError):
        return None


def _norm(value: float, low: float, high: float, invert: bool = False) -> float:
    if high == low:
        return 50.0
    clamped = max(low, min(high, value))
    score   = (clamped - low) / (high - low) * 100
    return round(100 - score if invert else score, 1)


# ── Sub-scorers ───────────────────────────────────────────────────────────────

def _management(info: dict) -> dict:
    insider_raw = _s(info.get("heldPercentInsiders"))
    inst_raw    = _s(info.get("heldPercentInstitutions"))
    rec_mean    = _s(info.get("recommendationMean"))    # 1=Strong Buy … 5=Strong Sell
    n_analysts  = int(_s(info.get("numberOfAnalystOpinions")) or 0)

    insider_pct = round(insider_raw * 100, 2) if insider_raw is not None else None
    inst_pct    = round(inst_raw * 100, 2) if inst_raw is not None else None

    points, total = 0.0, 0.0

    # Insider ownership: 5–20% = aligned (skin in game); extremes penalised
    if insider_pct is not None:
        if insider_pct < 1:
            ins_score = 25.0
        elif insider_pct <= 20:
            ins_score = 50 + insider_pct * 2.5     # 50→100 across 0–20%
        else:
            ins_score = max(30.0, 100 - insider_pct)
        points += ins_score; total += 1

    # Analyst consensus (only when ≥3 analysts — small samples are noise)
    if rec_mean is not None and n_analysts >= 3:
        points += _norm(rec_mean, 1.0, 5.0, invert=True); total += 1

    # Institutional ownership: 30–80% = healthy validation
    if inst_pct is not None:
        points += _norm(inst_pct, 10.0, 90.0); total += 1

    flags = []
    if insider_pct is not None and insider_pct < 1:
        flags.append("LOW_INSIDER_OWNERSHIP")
    if rec_mean is not None and n_analysts >= 3 and rec_mean > 3.5:
        flags.append("ANALYST_BEARISH")

    return {
        "insider_ownership_pct":    insider_pct,
        "institutional_pct":        inst_pct,
        "analyst_consensus":        rec_mean,
        "n_analysts":               n_analysts,
        "flags":                    flags,
        "score":                    round(points / total, 1) if total > 0 else 50.0,
    }


def _gm_trend(income_hist: list[dict]) -> float | None:
    """Gross margin trend: percentage-point change per year (positive = improving)."""
    gms = []
    for period in income_hist[:5]:     # FMP list, newest first
        rev = _s(period.get("revenue"))
        gp  = _s(period.get("grossProfit"))
        if rev and rev > 0 and gp is not None:
            gms.append(gp / rev * 100)
    if len(gms) < 2:
        return None
    years = len(gms) - 1
    return round((gms[0] - gms[-1]) / years, 2)   # newest - oldest / years


def _revenue_consistency(income_hist: list[dict]) -> float | None:
    """Coefficient of variation of annual revenue — lower = more predictable."""
    revs = [_s(p.get("revenue")) for p in income_hist[:5]]
    revs = [r for r in revs if r and r > 0]
    if len(revs) < 3:
        return None
    try:
        cv = statistics.stdev(revs) / statistics.mean(revs)
        return round(cv, 3)
    except statistics.StatisticsError:
        return None


def _moat(info: dict, income_hist: list[dict]) -> dict:
    gm_raw  = _s(info.get("grossMargins"))
    gm_pct  = round(gm_raw * 100, 2) if gm_raw is not None else None
    gm_diff = _gm_trend(income_hist)    # pp/year

    # ROIC as economic moat proxy
    roic_raw = _s(info.get("returnOnAssets"))     # fallback
    roic_pct = round(roic_raw * 100, 2) if roic_raw is not None else None

    points, total = 0.0, 0.0

    # Gross margin level: 40%+ = strong pricing power
    if gm_pct is not None:
        points += _norm(gm_pct, 0.0, 65.0); total += 1

    # Gross margin trend: stable or improving = durable moat
    if gm_diff is not None:
        points += _norm(gm_diff, -8.0, 5.0); total += 1

    # ROIC level: >15% = economic moat above cost of capital
    if roic_pct is not None:
        points += _norm(roic_pct, -5.0, 25.0); total += 1

    if gm_pct is None:
        moat_flag = "UNKNOWN"
    elif gm_pct >= 40:
        moat_flag = "STRONG"
    elif gm_pct >= 20:
        moat_flag = "MODERATE"
    else:
        moat_flag = "WEAK"

    flags = []
    if gm_diff is not None and gm_diff < -3:
        flags.append("MARGIN_EROSION")
    if roic_pct is not None and roic_pct < 8:
        flags.append("ROIC_BELOW_WACC")

    return {
        "gross_margin_pct":   gm_pct,
        "gm_trend_pp_yr":     gm_diff,
        "roic_pct":           roic_pct,
        "moat_flag":          moat_flag,
        "flags":              flags,
        "score":              round(points / total, 1) if total > 0 else 50.0,
    }


def _earnings_quality(info: dict, income_hist: list[dict],
                      cashflow_hist: list[dict]) -> dict:
    fcf    = _s(info.get("freeCashflow"))
    net_ni = _s(info.get("netIncomeToCommon"))

    # FCF / Net Income — >1 means reported earnings are backed by real cash
    fcf_to_ni = None
    if fcf is not None and net_ni and net_ni > 0:
        fcf_to_ni = round(fcf / net_ni, 2)

    # Operating cash flow / Net income (accrual quality)
    ocf_to_ni = None
    if cashflow_hist and income_hist:
        ocf = _s(cashflow_hist[0].get("operatingCashFlow"))
        ni  = _s(income_hist[0].get("netIncome"))
        if ocf is not None and ni and ni > 0:
            ocf_to_ni = round(ocf / ni, 2)

    # Revenue consistency
    rev_cv = _revenue_consistency(income_hist)

    points, total = 0.0, 0.0

    if fcf_to_ni is not None:
        points += _norm(min(fcf_to_ni, 3.0), 0.0, 2.0); total += 1   # cap at 3×

    if ocf_to_ni is not None:
        points += _norm(min(ocf_to_ni, 3.0), 0.0, 2.0); total += 1

    if rev_cv is not None:
        points += _norm(rev_cv, 0.0, 1.0, invert=True); total += 1   # lower CV = better

    flags = []
    if fcf_to_ni is not None and fcf_to_ni < 0.5:
        flags.append("LOW_FCF_CONVERSION")
    if ocf_to_ni is not None and ocf_to_ni < 0.7:
        flags.append("ACCRUAL_CONCERN")
    if rev_cv is not None and rev_cv > 0.5:
        flags.append("VOLATILE_REVENUE")

    return {
        "fcf_to_net_income":      fcf_to_ni,
        "ocf_to_net_income":      ocf_to_ni,
        "revenue_consistency_cv": rev_cv,
        "flags":                  flags,
        "score":                  round(points / total, 1) if total > 0 else 50.0,
    }


# ── Entry point ───────────────────────────────────────────────────────────────

def compute(data: dict) -> dict:
    info         = data.get("info", {})
    income_hist  = data.get("income", [])
    cashflow_h   = data.get("cashflow", [])

    mgmt   = _management(info)
    moat   = _moat(info, income_hist)
    eq     = _earnings_quality(info, income_hist, cashflow_h)

    # Aggregate qualitative score (equal weight across three dimensions)
    scores = [mgmt["score"], moat["score"], eq["score"]]
    agg    = round(sum(scores) / len(scores), 1)

    all_flags = mgmt["flags"] + moat["flags"] + eq["flags"]

    return {
        "management":      mgmt,
        "moat":            moat,
        "earnings_quality": eq,
        "overall_score":   agg,
        "all_flags":       all_flags,
    }
