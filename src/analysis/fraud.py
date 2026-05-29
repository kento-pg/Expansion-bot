"""
Fraud & earnings manipulation detection.
  - Beneish M-Score (8 variables)
  - Sloan Accrual Ratio
  - Days Sales Receivable trend
  - Inventory anomaly flag
  - Revenue vs receivables divergence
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


# ── Beneish M-Score ───────────────────────────────────────────────────────────

def _dsri(rec_t: float, sales_t: float, rec_t1: float, sales_t1: float) -> float | None:
    """Days Sales Receivable Index."""
    r, s, r1, s1 = _s(rec_t), _s(sales_t), _s(rec_t1), _s(sales_t1)
    if r and s and r1 and s1 and s > 0 and s1 > 0:
        return (r / s) / (r1 / s1)
    return None


def _gmi(gp_t: float, sales_t: float, gp_t1: float, sales_t1: float) -> float | None:
    """Gross Margin Index."""
    gp, s, gp1, s1 = _s(gp_t), _s(sales_t), _s(gp_t1), _s(sales_t1)
    if gp and s and gp1 and s1 and s > 0 and s1 > 0 and gp > 0:
        return (gp1 / s1) / (gp / s)
    return None


def _aqi(ca_t: float, ppe_t: float, ta_t: float,
         ca_t1: float, ppe_t1: float, ta_t1: float) -> float | None:
    """Asset Quality Index."""
    vals = [_s(v) for v in (ca_t, ppe_t, ta_t, ca_t1, ppe_t1, ta_t1)]
    if any(v is None for v in vals) or vals[2] == 0 or vals[5] == 0:
        return None
    ca, ppe, ta, ca1, ppe1, ta1 = vals
    return (1 - (ca + ppe) / ta) / (1 - (ca1 + ppe1) / ta1)


def _sgi(sales_t: float, sales_t1: float) -> float | None:
    """Sales Growth Index."""
    s, s1 = _s(sales_t), _s(sales_t1)
    if s and s1 and s1 > 0:
        return s / s1
    return None


def _depi(dep_t: float, ppe_dep_t: float,
          dep_t1: float, ppe_dep_t1: float) -> float | None:
    """Depreciation Index."""
    vals = [_s(v) for v in (dep_t, ppe_dep_t, dep_t1, ppe_dep_t1)]
    if any(v is None for v in vals):
        return None
    d, pd, d1, pd1 = vals
    denom_t  = d  + pd  if (d  + pd)  > 0 else None
    denom_t1 = d1 + pd1 if (d1 + pd1) > 0 else None
    if not denom_t or not denom_t1:
        return None
    return (d1 / denom_t1) / (d / denom_t)


def _sgai(sga_t: float, sales_t: float,
          sga_t1: float, sales_t1: float) -> float | None:
    """SGA Expense Index."""
    sg, s, sg1, s1 = _s(sga_t), _s(sales_t), _s(sga_t1), _s(sales_t1)
    if sg and s and sg1 and s1 and s > 0 and s1 > 0:
        return (sg / s) / (sg1 / s1)
    return None


def _lvgi(ltd_t: float, cl_t: float, ta_t: float,
          ltd_t1: float, cl_t1: float, ta_t1: float) -> float | None:
    """Leverage Index."""
    vals = [_s(v) for v in (ltd_t, cl_t, ta_t, ltd_t1, cl_t1, ta_t1)]
    if any(v is None for v in vals) or vals[2] == 0 or vals[5] == 0:
        return None
    ltd, cl, ta, ltd1, cl1, ta1 = vals
    return ((ltd + cl) / ta) / ((ltd1 + cl1) / ta1)


def _tata(ni_t: float, cfo_t: float, ta_t: float) -> float | None:
    """Total Accruals to Total Assets."""
    ni, cfo, ta = _s(ni_t), _s(cfo_t), _s(ta_t)
    if ni is not None and cfo is not None and ta and ta > 0:
        return (ni - cfo) / ta
    return None


def beneish_m_score(t: dict, t1: dict) -> dict:
    """
    Compute Beneish M-Score from two periods of financial data.
    t  = current period, t1 = prior period.
    Keys expected: revenue, gross_profit, receivables, total_assets,
                   current_assets, ppe, depreciation, sga_expense,
                   long_term_debt, current_liabilities, net_income, cfo.
    """
    dsri = _dsri(t.get("receivables"), t.get("revenue"),
                 t1.get("receivables"), t1.get("revenue"))
    gmi  = _gmi(t.get("gross_profit"), t.get("revenue"),
                t1.get("gross_profit"), t1.get("revenue"))
    aqi  = _aqi(t.get("current_assets"), t.get("ppe"), t.get("total_assets"),
                t1.get("current_assets"), t1.get("ppe"), t1.get("total_assets"))
    sgi  = _sgi(t.get("revenue"), t1.get("revenue"))
    depi = _depi(t.get("depreciation"), t.get("ppe"),
                 t1.get("depreciation"), t1.get("ppe"))
    sgai = _sgai(t.get("sga_expense"), t.get("revenue"),
                 t1.get("sga_expense"), t1.get("revenue"))
    lvgi = _lvgi(t.get("long_term_debt"), t.get("current_liabilities"), t.get("total_assets"),
                 t1.get("long_term_debt"), t1.get("current_liabilities"), t1.get("total_assets"))
    tata = _tata(t.get("net_income"), t.get("cfo"), t.get("total_assets"))

    components = {
        "DSRI": dsri, "GMI": gmi, "AQI": aqi, "SGI": sgi,
        "DEPI": depi, "SGAI": sgai, "LVGI": lvgi, "TATA": tata,
    }

    # Weighted formula
    weights = {
        "DSRI": -4.840, "GMI": 0.920, "AQI": 0.528, "SGI": 0.404,
        "DEPI": 0.892, "SGAI": 0.115, "LVGI": 0.172, "TATA": 4.679,
    }
    intercept = -4.840
    # Correct Beneish weights:
    w = {"DSRI":0.920,"GMI":0.528,"AQI":0.404,"SGI":0.892,
         "DEPI":0.115,"SGAI":0.172,"LVGI":4.679,"TATA":-4.840}

    available = {k: v for k, v in components.items() if v is not None}
    if len(available) < 4:
        return {"m_score": None, "flag": "insufficient_data", "components": components}

    m = -4.840
    beneish_weights = {
        "DSRI": 0.920, "GMI": 0.528, "AQI": 0.404, "SGI": 0.892,
        "DEPI": 0.115, "SGAI": 0.172, "LVGI": 4.679, "TATA": -4.840,
    }
    for k, bw in beneish_weights.items():
        if k in available:
            m += bw * available[k]

    flag = "HIGH_RISK" if m > config.BENEISH_M_THRESHOLD else "CLEAN"
    return {
        "m_score":    round(m, 3),
        "flag":       flag,
        "threshold":  config.BENEISH_M_THRESHOLD,
        "components": {k: round(v, 4) if v is not None else None
                       for k, v in components.items()},
    }


# ── Sloan Accrual Ratio ───────────────────────────────────────────────────────

def sloan_accrual(net_income: float, cfo: float, cfi: float,
                  avg_total_assets: float) -> dict:
    """
    Sloan Accrual Ratio = (NI - CFO - CFI) / Avg Total Assets.
    High positive accrual → earnings not backed by cash.
    """
    ni, cf, cfi_, ta = _s(net_income), _s(cfo), _s(cfi), _s(avg_total_assets)
    if ni is None or cf is None or cfi_ is None or not ta or ta == 0:
        return {"accrual_ratio": None, "flag": "insufficient_data"}

    ratio = (ni - cf - cfi_) / ta
    flag  = "HIGH_ACCRUAL" if ratio > config.SLOAN_ACCRUAL_FLAG else "CLEAN"
    return {"accrual_ratio": round(ratio, 4), "flag": flag}


# ── Receivables anomaly ───────────────────────────────────────────────────────

def receivables_anomaly(rev_series: list[float], rec_series: list[float]) -> dict:
    """
    Flag if receivables grow significantly faster than revenue (>1.5× ratio).
    Indicative of channel stuffing or bad debt buildup.
    """
    if len(rev_series) < 2 or len(rec_series) < 2:
        return {"flag": "insufficient_data"}

    rev_growth = (rev_series[-1] - rev_series[-2]) / abs(rev_series[-2]) if rev_series[-2] else None
    rec_growth = (rec_series[-1] - rec_series[-2]) / abs(rec_series[-2]) if rec_series[-2] else None

    if rev_growth is None or rec_growth is None:
        return {"flag": "insufficient_data"}

    ratio = rec_growth / rev_growth if rev_growth > 0 else None
    flag  = "ANOMALY" if ratio and ratio > 1.5 else "CLEAN"
    return {
        "revenue_growth_pct":    round(rev_growth * 100, 2),
        "receivables_growth_pct": round(rec_growth * 100, 2),
        "receivables_to_revenue_ratio": round(ratio, 2) if ratio else None,
        "flag": flag,
    }


# ── Inventory anomaly ─────────────────────────────────────────────────────────

def inventory_anomaly(rev_series: list[float], inv_series: list[float]) -> dict:
    if len(rev_series) < 2 or len(inv_series) < 2:
        return {"flag": "insufficient_data"}

    rev_growth = (rev_series[-1] - rev_series[-2]) / abs(rev_series[-2]) if rev_series[-2] else None
    inv_growth = (inv_series[-1] - inv_series[-2]) / abs(inv_series[-2]) if inv_series[-2] else None

    if rev_growth is None or inv_growth is None:
        return {"flag": "insufficient_data"}

    flag = "ANOMALY" if inv_growth > 0 and rev_growth < inv_growth * 0.5 else "CLEAN"
    return {
        "revenue_growth_pct":   round(rev_growth * 100, 2),
        "inventory_growth_pct": round(inv_growth * 100, 2),
        "flag": flag,
    }


# ── Main compute ──────────────────────────────────────────────────────────────

def _extract(income_list: list[dict], field: str) -> list[float]:
    out = []
    for row in reversed(income_list):
        v = _s(row.get(field))
        if v is not None:
            out.append(v)
    return out


def compute(data: dict) -> dict:
    info     = data.get("info", {})
    income   = data.get("income", [])   # FMP list, newest first
    balance  = data.get("balance", [])
    cashflow = data.get("cashflow", [])

    def _i(lst, field): return lst[0].get(field) if lst else None
    def _i1(lst, field): return lst[1].get(field) if len(lst) > 1 else None

    t = {
        "revenue":            _s(_i(income, "revenue")),
        "gross_profit":       _s(_i(income, "grossProfit")),
        "receivables":        _s(_i(balance, "netReceivables")),
        "total_assets":       _s(_i(balance, "totalAssets")),
        "current_assets":     _s(_i(balance, "totalCurrentAssets")),
        "ppe":                _s(_i(balance, "propertyPlantEquipmentNet")),
        "depreciation":       _s(_i(cashflow, "depreciationAndAmortization")),
        "sga_expense":        _s(_i(income, "sellingGeneralAndAdministrativeExpenses")),
        "long_term_debt":     _s(_i(balance, "longTermDebt")),
        "current_liabilities": _s(_i(balance, "totalCurrentLiabilities")),
        "net_income":         _s(_i(income, "netIncome")),
        "cfo":                _s(_i(cashflow, "operatingCashFlow")),
    }
    t1 = {
        "revenue":            _s(_i1(income, "revenue")),
        "gross_profit":       _s(_i1(income, "grossProfit")),
        "receivables":        _s(_i1(balance, "netReceivables")),
        "total_assets":       _s(_i1(balance, "totalAssets")),
        "current_assets":     _s(_i1(balance, "totalCurrentAssets")),
        "ppe":                _s(_i1(balance, "propertyPlantEquipmentNet")),
        "depreciation":       _s(_i1(cashflow, "depreciationAndAmortization")),
        "sga_expense":        _s(_i1(income, "sellingGeneralAndAdministrativeExpenses")),
        "long_term_debt":     _s(_i1(balance, "longTermDebt")),
        "current_liabilities": _s(_i1(balance, "totalCurrentLiabilities")),
    }

    m_score = beneish_m_score(t, t1)

    cfo_val = _s(_i(cashflow, "operatingCashFlow"))
    cfi_val = _s(_i(cashflow, "investingCashFlow"))
    ni_val  = _s(_i(income,   "netIncome"))
    ta_cur  = _s(_i(balance,  "totalAssets"))
    ta_pre  = _s(_i1(balance, "totalAssets"))
    avg_ta  = ((ta_cur + ta_pre) / 2) if ta_cur and ta_pre else ta_cur

    sloan = sloan_accrual(ni_val, cfo_val, cfi_val, avg_ta)

    rev_series = _extract(income, "revenue")
    rec_series = _extract(balance, "netReceivables")
    inv_series = _extract(balance, "inventory")

    rec_flag = receivables_anomaly(rev_series, rec_series)
    inv_flag = inventory_anomaly(rev_series, inv_series)

    # Overall risk level
    flags = [
        m_score.get("flag") == "HIGH_RISK",
        sloan.get("flag") == "HIGH_ACCRUAL",
        rec_flag.get("flag") == "ANOMALY",
        inv_flag.get("flag") == "ANOMALY",
    ]
    risk_count = sum(flags)
    overall    = "HIGH" if risk_count >= 2 else ("MEDIUM" if risk_count == 1 else "LOW")

    return {
        "beneish":          m_score,
        "sloan_accrual":    sloan,
        "receivables":      rec_flag,
        "inventory":        inv_flag,
        "fraud_flags":      risk_count,
        "overall_risk":     overall,
    }
