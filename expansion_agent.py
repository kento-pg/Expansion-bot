"""
expansion_agent.py — Corporate Expansion Intelligence runner.

Usage:
  python expansion_agent.py           # fetch, classify, save report, push to Notion
  python expansion_agent.py --dry-run # fetch and classify only, no save/push
  python expansion_agent.py --no-notion  # save report locally, skip Notion
"""
from __future__ import annotations

import argparse
import sys
import os
from datetime import datetime, timezone, timedelta

sys.path.insert(0, os.path.dirname(__file__))

from dotenv import load_dotenv
load_dotenv()

from src.expansion.fetcher     import fetch_all
from src.expansion.classifier  import classify_all
from src.expansion.reporter    import save_report
from src.export.notion_publisher import publish_to_notion

_WIB = timezone(timedelta(hours=7))


def main() -> None:
    parser = argparse.ArgumentParser(description="Corporate Expansion Intelligence")
    parser.add_argument("--dry-run",    action="store_true", help="Fetch and classify only")
    parser.add_argument("--no-notion",  action="store_true", help="Skip Notion publish")
    parser.add_argument("--fmp-key",    default=os.getenv("FMP_API_KEY", ""), help="FMP API key")
    args = parser.parse_args()

    ts = datetime.now(_WIB)
    print(f"\n[{ts.strftime('%Y-%m-%d %H:%M')} WIB] — EXPANSION SCAN START {'─'*30}")

    # ── 1. Fetch ──────────────────────────────────────────────────────────────
    raw_articles = fetch_all(api_key=args.fmp_key)

    # ── 2. Classify ───────────────────────────────────────────────────────────
    articles = classify_all(raw_articles)

    if args.dry_run:
        print(f"\n[Dry run] {len(articles)} relevant articles found. Exiting without saving.")
        for a in articles[:5]:
            print(f"  {a['deal_type']:12s} | {','.join(a['companies']):20s} | {a['title'][:80]}")
        return

    # ── 3. Save report ────────────────────────────────────────────────────────
    report_path = save_report(articles, ts=ts, directory="reports")

    # ── 4. Push to Notion ─────────────────────────────────────────────────────
    if not args.no_notion:
        try:
            publish_to_notion(report_path, ts=ts)
        except Exception as e:
            print(f"[Notion-Expansion] {e}")

    print(f"\n[{datetime.now(_WIB).strftime('%Y-%m-%d %H:%M')} WIB] — EXPANSION SCAN DONE {'─'*31}\n")


if __name__ == "__main__":
    main()
