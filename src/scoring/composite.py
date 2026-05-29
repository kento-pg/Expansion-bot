"""
Composite scoring engine: weights each category 0–100 and produces a final rank.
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


def _norm(value: float, low: float, high: float,
          invert: bool = False) -> float:
    """Normalize value to 0–100 within [low, high] range."""
    if high == low:
        return 50.0
    clamped = max(low, min(high, value))
    score   = (clamped - low) / (high - low) * 100
    return round(100 - score if invert else score, 1)


# ── Category scorers ──────────────────────────────────────────────────────────

def score_valuation(v: dict) -> float:
    points, total = 0.0, 0.0

    pe = _s(v.get("pe_trailing"))
    if pe is not None and pe > 0:
        points += _norm(pe, 5, 40, invert=True); total += 1

    pb = _s(v.get("pb"))
    if pb is not None and pb > 0:
        points += _norm(pb, 0.5, 5, invert=True); total += 1

    ev_eb = _s(v.get("ev_ebitda"))
    if ev_eb is not None and ev_eb > 0:
        points += _norm(ev_eb, 3, 25, invert=True); total += 1

    peg = _s(v.get("peg"))
    if peg is not None:
        points += _norm(peg, 0, 3, invert=True); total += 1

    upside = _s(v.get("upside_to_graham_pct"))
    if upside is not None:
        points += _norm(upside, -50, 100); total += 1

    return round(points / total, 1) if total > 0 else 50.0


def score_profitability(p: dict) -> float:
    points, total = 0.0, 0.0

    for metric, lo, hi in [
        ("net_margin_pct",       0,  30),
        ("operating_margin_pct", 0,  35),
        ("roe_pct",             -5,  30),
        ("roa_pct",             -2,  20),
        ("roic_pct",            -5,  25),
        ("fcf_margin_pct",       0,  25),
    ]:
        v = _s(p.get(metric))
        if v is not None:
            points += _norm(v, lo, hi); total += 1

    return round(points / total, 1) if total > 0 else 50.0


def score_growth(g: dict) -> float:
    points, total = 0.0, 0.0

    for metric, lo, hi in [
        ("revenue_growth_yoy_pct",  -10, 30),
        ("eps_growth_yoy_pct",      -20, 40),
        ("revenue_cagr_3yr_pct",     -5, 25),
        ("fcf_cagr_3yr_pct",         -5, 25),
    ]:
        v = _s(g.get(metric))
        if v is not None:
            points += _norm(v, lo, hi); total += 1

    return round(points / total, 1) if total > 0 else 50.0


def score_solvency(s: dict) -> float:
    points, total = 0.0, 0.0

    cr = _s(s.get("current_ratio"))
    if cr is not None:
        points += _norm(cr, 0.5, 3.0); total += 1

    de = _s(s.get("debt_to_equity"))
    if de is not None:
        points += _norm(de, 0, 3, invert=True); total += 1

    ic = _s(s.get("interest_coverage"))
    if ic is not None:
        points += _norm(ic, 0, 10); total += 1

    zone = s.get("altman_zone", "")
    z_score = {"safe": 100, "grey": 50, "distress": 0, "unknown": 50}.get(zone, 50)
    points += z_score; total += 1

    return round(points / total, 1) if total > 0 else 50.0


def score_qualitative(q: dict) -> float:
    """Aggregate qualitative score from management + moat + earnings quality."""
    return q.get("overall_score", 50.0)


def score_fraud(f: dict) -> float:
    """Fraud score: 100 = clean, 0 = high manipulation risk."""
    risk = f.get("overall_risk", "LOW")
    base = {"LOW": 100, "MEDIUM": 60, "HIGH": 20}.get(risk, 50)

    m_score = _s(f.get("beneish", {}).get("m_score"))
    if m_score is not None:
        m_penalty = max(0, (m_score - config.BENEISH_M_THRESHOLD) * 10)
        base = max(0, base - m_penalty)

    return round(base, 1)


# ── Composite ─────────────────────────────────────────────────────────────────

def compute(analysis: dict) -> dict:
    """
    analysis keys: valuation, profitability, growth, solvency, fraud
    Returns final composite score and category breakdown.
    """
    w = config.SCORE_WEIGHTS

    scores = {
        "valuation":     score_valuation(analysis.get("valuation", {})),
        "profitability": score_profitability(analysis.get("profitability", {})),
        "growth":        score_growth(analysis.get("growth", {})),
        "solvency":      score_solvency(analysis.get("solvency", {})),
        "fraud":         score_fraud(analysis.get("fraud", {})),
        "qualitative":   score_qualitative(analysis.get("qualitative", {})),
    }

    composite = sum(scores[k] * w[k] for k in w)

    if composite >= 70:
        signal = "BUY"
    elif composite >= 50:
        signal = "HOLD"
    else:
        signal = "AVOID"

    return {
        "composite_score": round(composite, 1),
        "signal":          signal,
        "breakdown":       scores,
        "weights":         w,
    }
