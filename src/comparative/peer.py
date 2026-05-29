"""
Peer comparison: percentile ranking vs sector/industry peers.
"""
from __future__ import annotations
import math
from typing import Any


def _s(v) -> float | None:
    try:
        f = float(v)
        return None if math.isnan(f) or math.isinf(f) else f
    except (TypeError, ValueError):
        return None


METRICS = [
    "pe_trailing", "pb", "ps", "ev_ebitda",
    "gross_margin_pct", "operating_margin_pct", "net_margin_pct",
    "roe_pct", "roa_pct",
    "revenue_growth_yoy_pct", "eps_growth_yoy_pct",
    "current_ratio", "debt_to_equity",
]

# For these metrics, LOWER is better
LOWER_IS_BETTER = {"pe_trailing", "pb", "ps", "ev_ebitda", "debt_to_equity"}


def percentile_rank(value: float, peer_values: list[float],
                    lower_is_better: bool = False) -> float | None:
    """Return 0–100 percentile rank of value among peers."""
    clean = [v for v in peer_values if v is not None]
    if not clean or value is None:
        return None
    below = sum(1 for v in clean if v < value)
    rank  = below / len(clean) * 100
    return round((100 - rank) if lower_is_better else rank, 1)


def compare(target: dict, peers: list[dict]) -> dict:
    """
    Compare target stock's metrics against a list of peer metric dicts.
    Returns percentile rank for each metric.
    """
    result = {}
    for metric in METRICS:
        target_val  = _s(target.get(metric))
        peer_vals   = [_s(p.get(metric)) for p in peers]
        peer_vals   = [v for v in peer_vals if v is not None]
        lower_better = metric in LOWER_IS_BETTER

        rank = percentile_rank(target_val, peer_vals, lower_better)
        result[metric] = {
            "value":      target_val,
            "percentile": rank,
            "peer_median": _median(peer_vals),
            "peer_count":  len(peer_vals),
        }

    result["overall_percentile"] = _overall_percentile(result)
    return result


def _median(values: list[float]) -> float | None:
    clean = sorted(v for v in values if v is not None)
    if not clean:
        return None
    n = len(clean)
    if n % 2 == 1:
        return round(clean[n // 2], 2)
    return round((clean[n // 2 - 1] + clean[n // 2]) / 2, 2)


def _overall_percentile(comparison: dict) -> float | None:
    ranks = [v["percentile"] for v in comparison.values()
             if isinstance(v, dict) and v.get("percentile") is not None]
    if not ranks:
        return None
    return round(sum(ranks) / len(ranks), 1)
