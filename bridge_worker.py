"""
Called by Macro_Orchestrator via subprocess.
Outputs JSON array of fundamental results to stdout.

Usage:
    python bridge_worker.py TICKER [TICKER ...] --market US|IDX
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

from src.data import fetcher_us, fetcher_id
from src.analysis import valuation, profitability, solvency, growth, fraud
from src.scoring import composite
from datetime import datetime


def analyze(ticker: str, market: str) -> dict | None:
    try:
        if market == "IDX":
            data = fetcher_id.load(ticker)
        else:
            data = fetcher_us.load(ticker)

        analysis = {
            "valuation":     valuation.compute(data),
            "profitability": profitability.compute(data),
            "solvency":      solvency.compute(data),
            "growth":        growth.compute(data),
            "fraud":         fraud.compute(data),
        }
        score_result = composite.compute(analysis)
        info = data.get("info", {})
        return {
            "ticker":    ticker,
            "market":    market,
            "name":      info.get("longName", ticker),
            "sector":    info.get("sector", ""),
            "industry":  info.get("industry", ""),
            "price":     info.get("currentPrice") or info.get("regularMarketPrice"),
            "currency":  info.get("currency", "USD"),
            "score":     score_result,
            "screened_at": datetime.utcnow().isoformat(),
        }
    except Exception as e:
        print(f"[worker] {ticker} error: {e}", file=sys.stderr)
        return None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("tickers", nargs="+")
    parser.add_argument("--market", default="US")
    args = parser.parse_args()

    results = []
    for t in args.tickers:
        r = analyze(t, args.market)
        if r:
            results.append(r)

    json.dump(results, sys.stdout, default=str)


if __name__ == "__main__":
    main()
