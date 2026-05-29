"""
screener.py — Main entry point for fundamental stock screening.

Usage:
  python screener.py AAPL MSFT GOOGL                  # US stocks
  python screener.py BBCA TLKM ASII --market IDX      # IDX stocks
  python screener.py AAPL BBCA --market MIXED         # both markets
  python screener.py --list watchlist.txt             # from file
  python screener.py AAPL --detail                   # verbose output
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime

from rich.console import Console
from rich.table import Table
from rich import box
from rich.panel import Panel
from rich.text import Text

sys.path.insert(0, os.path.dirname(__file__))

from src.data import fetcher_us, fetcher_id
from src.analysis import valuation, profitability, solvency, growth, fraud, qualitative
from src.comparative import peer, historical
from src.scoring import composite

console = Console()


# ── Core pipeline ─────────────────────────────────────────────────────────────

def analyze(ticker: str, market: str = "US") -> dict:
    console.print(f"  [cyan]→ Loading {ticker} ({market})…[/cyan]")

    if market == "IDX":
        data = fetcher_id.load(ticker)
    else:
        data = fetcher_us.load(ticker)

    val_result  = valuation.compute(data)
    prof_result = profitability.compute(data)
    solv_result = solvency.compute(data)
    grow_result = growth.compute(data)
    frau_result = fraud.compute(data)
    hist_result = historical.compute(data)
    qual_result = qualitative.compute(data)

    analysis = {
        "valuation":     val_result,
        "profitability": prof_result,
        "solvency":      solv_result,
        "growth":        grow_result,
        "fraud":         frau_result,
        "historical":    hist_result,
        "qualitative":   qual_result,
    }

    score_result = composite.compute(analysis)

    # Peer comparison (US only via FMP)
    peer_result = {}
    if market == "US" and data.get("peers"):
        try:
            peer_data = []
            for p_ticker in data["peers"][:6]:
                pd = fetcher_us.load(p_ticker)
                peer_data.append({
                    **valuation.compute(pd),
                    **profitability.compute(pd),
                    **solvency.compute(pd),
                    **growth.compute(pd),
                })
            flat_target = {**val_result, **prof_result, **solv_result, **grow_result}
            peer_result = peer.compare(flat_target, peer_data)
        except Exception as e:
            console.print(f"  [yellow]Peer comparison skipped: {e}[/yellow]")

    return {
        "ticker":     ticker,
        "market":     market,
        "timestamp":  datetime.now().isoformat(),
        "info": {
            "name":     data.get("info", {}).get("longName", ticker),
            "sector":   data.get("info", {}).get("sector", ""),
            "industry": data.get("info", {}).get("industry", ""),
            "currency": data.get("info", {}).get("currency", "USD"),
            "price":    data.get("info", {}).get("currentPrice") or data.get("info", {}).get("regularMarketPrice"),
        },
        "analysis":   analysis,
        "score":      score_result,
        "peers":      peer_result,
    }


# ── Display ───────────────────────────────────────────────────────────────────

def _color_score(s: float) -> str:
    if s >= 70: return "green"
    if s >= 50: return "yellow"
    return "red"


def _signal_style(sig: str) -> str:
    return {"BUY": "bold green", "HOLD": "bold yellow", "AVOID": "bold red"}.get(sig, "white")


def print_summary_table(results: list[dict]) -> None:
    t = Table(title="Fundamental Screener Results", box=box.ROUNDED,
              show_header=True, header_style="bold cyan")

    t.add_column("Ticker",   style="bold white", width=8)
    t.add_column("Name",     width=22, overflow="fold")
    t.add_column("Market",   width=5)
    t.add_column("Price",    justify="right", width=9)
    t.add_column("P/E",      justify="right", width=7)
    t.add_column("P/B",      justify="right", width=7)
    t.add_column("ROE%",     justify="right", width=7)
    t.add_column("Rev Grw%", justify="right", width=8)
    t.add_column("Moat",     justify="center", width=9)
    t.add_column("Score",    justify="right", width=7)
    t.add_column("Signal",   justify="center", width=7)
    t.add_column("Fraud",    justify="center", width=8)

    for r in sorted(results, key=lambda x: x["score"]["composite_score"], reverse=True):
        info  = r["info"]
        val   = r["analysis"]["valuation"]
        prof  = r["analysis"]["profitability"]
        grw   = r["analysis"]["growth"]
        frau  = r["analysis"]["fraud"]
        qual  = r["analysis"].get("qualitative", {})
        sc    = r["score"]

        score_str  = f"[{_color_score(sc['composite_score'])}]{sc['composite_score']}[/]"
        signal_str = f"[{_signal_style(sc['signal'])}]{sc['signal']}[/]"
        fraud_risk = frau.get("overall_risk", "?")
        fraud_col  = {"LOW": "green", "MEDIUM": "yellow", "HIGH": "red"}.get(fraud_risk, "white")

        moat_flag  = qual.get("moat", {}).get("moat_flag", "—")
        moat_col   = {"STRONG": "green", "MODERATE": "yellow", "WEAK": "red"}.get(moat_flag, "white")

        price = info.get("price")
        cur   = "Rp" if r["market"] == "IDX" else "$"

        t.add_row(
            r["ticker"],
            info.get("name", "")[:22],
            r["market"],
            f"{cur}{price:,.0f}" if price else "—",
            f"{val.get('pe_trailing', '—')}" if val.get("pe_trailing") else "—",
            f"{val.get('pb', '—')}" if val.get("pb") else "—",
            f"{prof.get('roe_pct', '—')}" if prof.get("roe_pct") else "—",
            f"{grw.get('revenue_growth_yoy_pct', '—')}" if grw.get("revenue_growth_yoy_pct") else "—",
            f"[{moat_col}]{moat_flag}[/]",
            score_str,
            signal_str,
            f"[{fraud_col}]{fraud_risk}[/]",
        )

    console.print(t)


def print_detail(r: dict) -> None:
    info = r["info"]
    sc   = r["score"]
    val  = r["analysis"]["valuation"]
    prof = r["analysis"]["profitability"]
    solv = r["analysis"]["solvency"]
    grw  = r["analysis"]["growth"]
    frau = r["analysis"]["fraud"]
    hist = r["analysis"]["historical"]
    qual = r["analysis"].get("qualitative", {})

    title = f"[bold]{r['ticker']}[/bold] — {info.get('name','')} [{r['market']}]"
    console.print(Panel(title, expand=False))

    # Score breakdown
    bd = sc["breakdown"]
    score_lines = "\n".join(
        f"  {k:15s}: [{_color_score(v)}]{v:5.1f}[/]  (weight {sc['weights'][k]:.0%})"
        for k, v in bd.items()
    )
    console.print(Panel(
        f"Composite: [{_color_score(sc['composite_score'])}]{sc['composite_score']}[/] "
        f"→ [{_signal_style(sc['signal'])}]{sc['signal']}[/]\n\n{score_lines}",
        title="Score Breakdown"
    ))

    # Valuation
    def _fmt(v): return str(v) if v is not None else "—"
    val_txt = (
        f"P/E (trailing): {_fmt(val.get('pe_trailing'))}   P/E (fwd): {_fmt(val.get('pe_forward'))}\n"
        f"P/B: {_fmt(val.get('pb'))}   P/S: {_fmt(val.get('ps'))}   EV/EBITDA: {_fmt(val.get('ev_ebitda'))}\n"
        f"PEG: {_fmt(val.get('peg'))}   Graham Number: {_fmt(val.get('graham_number'))}\n"
        f"Upside to Graham: {_fmt(val.get('upside_to_graham_pct'))}%"
    )
    console.print(Panel(val_txt, title="Valuation"))

    # Profitability
    prof_txt = (
        f"Gross Margin: {_fmt(prof.get('gross_margin_pct'))}%   "
        f"Op Margin: {_fmt(prof.get('operating_margin_pct'))}%   "
        f"Net Margin: {_fmt(prof.get('net_margin_pct'))}%\n"
        f"ROE: {_fmt(prof.get('roe_pct'))}%   ROA: {_fmt(prof.get('roa_pct'))}%   "
        f"ROIC: {_fmt(prof.get('roic_pct'))}%   FCF Margin: {_fmt(prof.get('fcf_margin_pct'))}%"
    )
    console.print(Panel(prof_txt, title="Profitability"))

    # Solvency
    z = solv.get("altman_zone", "—")
    z_col = {"safe": "green", "grey": "yellow", "distress": "red"}.get(z, "white")
    solv_txt = (
        f"Current Ratio: {_fmt(solv.get('current_ratio'))}   "
        f"Quick Ratio: {_fmt(solv.get('quick_ratio'))}   "
        f"Cash Ratio: {_fmt(solv.get('cash_ratio'))}\n"
        f"D/E: {_fmt(solv.get('debt_to_equity'))}   "
        f"D/EBITDA: {_fmt(solv.get('debt_to_ebitda'))}   "
        f"Interest Coverage: {_fmt(solv.get('interest_coverage'))}×\n"
        f"Altman Z: {_fmt(solv.get('altman_z_score'))}  Zone: [{z_col}]{z}[/]"
    )
    console.print(Panel(solv_txt, title="Solvency & Liquidity"))

    # Growth
    grw_txt = (
        f"Revenue YoY: {_fmt(grw.get('revenue_growth_yoy_pct'))}%   "
        f"Rev CAGR 3yr: {_fmt(grw.get('revenue_cagr_3yr_pct'))}%   "
        f"Rev CAGR 5yr: {_fmt(grw.get('revenue_cagr_5yr_pct'))}%\n"
        f"EPS YoY: {_fmt(grw.get('eps_growth_yoy_pct'))}%   "
        f"EPS CAGR 3yr: {_fmt(grw.get('eps_cagr_3yr_pct'))}%   "
        f"FCF CAGR 3yr: {_fmt(grw.get('fcf_cagr_3yr_pct'))}%"
    )
    console.print(Panel(grw_txt, title="Growth"))

    # Fraud
    m    = frau.get("beneish", {})
    sl   = frau.get("sloan_accrual", {})
    risk_col = {"LOW": "green", "MEDIUM": "yellow", "HIGH": "red"}.get(frau.get("overall_risk"), "white")
    frau_txt = (
        f"Overall Risk: [{risk_col}]{frau.get('overall_risk')}[/]   Flags: {frau.get('fraud_flags', 0)}/4\n"
        f"Beneish M-Score: {_fmt(m.get('m_score'))} [{m.get('flag','')}]   "
        f"(threshold {m.get('threshold','')})\n"
        f"Sloan Accrual: {_fmt(sl.get('accrual_ratio'))} [{sl.get('flag','')}]\n"
        f"Receivables: {frau.get('receivables',{}).get('flag','')}   "
        f"Inventory: {frau.get('inventory',{}).get('flag','')}"
    )
    console.print(Panel(frau_txt, title="Fraud Detection"))

    # Qualitative
    if qual:
        mgmt = qual.get("management", {})
        moat = qual.get("moat", {})
        eq   = qual.get("earnings_quality", {})
        def _fmt_flag(flags): return ", ".join(flags) if flags else "none"
        moat_col = {"STRONG": "green", "MODERATE": "yellow", "WEAK": "red", "UNKNOWN": "white"}.get(
            moat.get("moat_flag", ""), "white")
        qual_txt = (
            f"Overall Qualitative Score: [{_color_score(qual.get('overall_score', 0))}]{qual.get('overall_score')}[/]\n"
            f"Flags: [yellow]{_fmt_flag(qual.get('all_flags', []))}[/]\n\n"
            f"[bold]Management[/bold] (score {mgmt.get('score', '—')})\n"
            f"  Insider: {mgmt.get('insider_ownership_pct', '—')}%   "
            f"Institutional: {mgmt.get('institutional_pct', '—')}%   "
            f"Analyst consensus: {mgmt.get('analyst_consensus', '—')} "
            f"({mgmt.get('n_analysts', 0)} analysts)\n\n"
            f"[bold]Moat[/bold] [{moat_col}]{moat.get('moat_flag', '—')}[/] (score {moat.get('score', '—')})\n"
            f"  Gross Margin: {moat.get('gross_margin_pct', '—')}%   "
            f"GM Trend: {moat.get('gm_trend_pp_yr', '—')} pp/yr   "
            f"ROIC proxy: {moat.get('roic_pct', '—')}%\n\n"
            f"[bold]Earnings Quality[/bold] (score {eq.get('score', '—')})\n"
            f"  FCF/NI: {eq.get('fcf_to_net_income', '—')}   "
            f"OCF/NI: {eq.get('ocf_to_net_income', '—')}   "
            f"Revenue CV: {eq.get('revenue_consistency_cv', '—')}"
        )
        console.print(Panel(qual_txt, title="Qualitative Analysis"))

    # vs Index
    idx_data = hist.get("vs_index", {})
    if idx_data:
        idx_txt = ""
        for period, d in idx_data.items():
            alpha = d.get("alpha_pct")
            a_col = "green" if alpha and alpha > 0 else "red"
            idx_txt += (
                f"{period}: Stock {_fmt(d.get('stock_return_pct'))}%  "
                f"Index {_fmt(d.get('index_return_pct'))}%  "
                f"Alpha [{a_col}]{_fmt(alpha)}%[/]\n"
            )
        console.print(Panel(idx_txt.strip(), title="vs Index Benchmark"))


# ── Save report ───────────────────────────────────────────────────────────────

def save_report(results: list[dict]) -> str:
    os.makedirs("reports", exist_ok=True)
    fname = f"reports/screen_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(fname, "w") as f:
        json.dump(results, f, indent=2, default=str)
    return fname


# ── CLI ───────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Fundamental Stock Screener")
    parser.add_argument("tickers", nargs="*", help="Ticker symbols")
    parser.add_argument("--market", default="US", choices=["US", "IDX", "MIXED"],
                        help="Market (default: US)")
    parser.add_argument("--list",   help="File with one ticker per line")
    parser.add_argument("--detail", action="store_true", help="Show detailed output")
    parser.add_argument("--save",   action="store_true", help="Save JSON report")
    args = parser.parse_args()

    tickers = list(args.tickers)
    if args.list:
        with open(args.list) as f:
            tickers += [line.strip() for line in f if line.strip()]

    if not tickers:
        parser.print_help()
        sys.exit(1)

    console.print(f"\n[bold cyan]Fundamental Screener[/bold cyan] — {len(tickers)} stock(s)\n")

    results = []
    for t in tickers:
        market = args.market
        if market == "MIXED":
            market = "IDX" if t.upper().endswith(".JK") or len(t) <= 4 and t.isalpha() and not any(
                c in t for c in "0123456789") else "US"
        try:
            r = analyze(t, market)
            results.append(r)
        except Exception as e:
            console.print(f"  [red]✗ {t}: {e}[/red]")

    if not results:
        console.print("[red]No results.[/red]")
        sys.exit(1)

    console.print()
    print_summary_table(results)

    if args.detail:
        for r in results:
            console.print()
            print_detail(r)

    if args.save:
        path = save_report(results)
        console.print(f"\n[dim]Report saved: {path}[/dim]")


if __name__ == "__main__":
    main()
