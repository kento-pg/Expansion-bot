"""
reporter.py — Render Corporate Expansion Intelligence report as markdown.
"""
from __future__ import annotations

import os
from collections import defaultdict
from datetime import datetime, timezone, timedelta

from src.expansion.companies import TRACKED_COMPANIES

_WIB = timezone(timedelta(hours=7))


def _emoji_deal(deal_type: str) -> str:
    return {
        "Acquisition":  "🔴",
        "Investment":   "💰",
        "Partnership":  "🤝",
        "Expansion":    "🚀",
        "Hiring":       "👥",
        "News":         "📰",
    }.get(deal_type, "📰")


def _build_company_index(articles: list[dict]) -> dict[str, list[dict]]:
    idx: dict[str, list[dict]] = defaultdict(list)
    for a in articles:
        for company in a.get("companies", []):
            idx[company].append(a)
    return idx


def _build_industry_index(articles: list[dict]) -> dict[str, list[dict]]:
    idx: dict[str, list[dict]] = defaultdict(list)
    for a in articles:
        for industry in a.get("industries", []):
            idx[industry].append(a)
    return idx


def _automation_articles(articles: list[dict]) -> list[dict]:
    return [a for a in articles if a.get("automation_play")]


def render_report(articles: list[dict], ts: datetime | None = None) -> str:
    ts     = ts or datetime.now(_WIB)
    ts_wib = ts.astimezone(_WIB)

    company_idx  = _build_company_index(articles)
    industry_idx = _build_industry_index(articles)
    auto_arts    = _automation_articles(articles)

    lines: list[str] = []
    lines.append(f"# Corporate Expansion Intelligence — {ts_wib.strftime('%Y-%m-%d %H:%M')} WIB")
    lines.append("")
    lines.append(f"_Corpus: **{len(articles)}** relevant articles · "
                 f"companies tracked: **{len(company_idx)}** · "
                 f"industries flagged: **{len(industry_idx)}**_")
    lines.append("")

    # ── At-a-glance table ─────────────────────────────────────────────────────
    lines.append("## At-a-Glance: Big Tech Expansion")
    lines.append("")
    lines.append("| Company | Signals | Top Industries | Automation Plays |")
    lines.append("|---|---:|---|---:|")
    for company in TRACKED_COMPANIES:
        arts = company_idx.get(company, [])
        if not arts:
            continue
        industries = []
        for a in arts:
            industries.extend(a.get("industries", []))
        top_ind = sorted(set(industries), key=lambda i: -industries.count(i))[:3]
        auto_n  = sum(1 for a in arts if a.get("automation_play"))
        lines.append(
            f"| **{company}** | {len(arts)} | {', '.join(top_ind) or '—'} | {auto_n} |"
        )
    lines.append("")

    # ── Industry heat map ─────────────────────────────────────────────────────
    if industry_idx:
        lines.append("## Industry Heat Map")
        lines.append("")
        lines.append("_Industries receiving the most big-tech attention (by article count)_")
        lines.append("")
        lines.append("| Industry | Articles | Companies Active |")
        lines.append("|---|---:|---|")
        sorted_industries = sorted(industry_idx.items(), key=lambda x: -len(x[1]))
        for industry, arts in sorted_industries[:12]:
            companies = sorted({c for a in arts for c in a.get("companies", [])})
            lines.append(f"| {industry} | {len(arts)} | {', '.join(companies)} |")
        lines.append("")

    # ── Automation play spotlight ─────────────────────────────────────────────
    if auto_arts:
        lines.append("## Automation Play Spotlight")
        lines.append("")
        lines.append("_Moves targeting traditional industries for AI automation_")
        lines.append("")
        for a in auto_arts[:10]:
            companies = ", ".join(a.get("companies", []))
            industries = ", ".join(a.get("industries", []))
            deal      = a.get("deal_type", "News")
            emoji     = _emoji_deal(deal)
            title     = a.get("title", "").replace("|", "·")
            url       = a.get("url", "")
            source    = a.get("source", "")
            head      = f"[{title}]({url})" if url and title else (title or "—")
            lines.append(f"- {emoji} **{companies}** → _{industries}_ | {deal}")
            lines.append(f"  {head} _({source})_")
        lines.append("")

    # ── Recent deal timeline ──────────────────────────────────────────────────
    lines.append("## Recent Deal & Expansion Timeline")
    lines.append("")
    acquisitions = [a for a in articles if a.get("deal_type") in ("Acquisition", "Investment")]
    other_moves  = [a for a in articles if a.get("deal_type") not in ("Acquisition", "Investment", "News")]
    featured     = (acquisitions + other_moves)[:20]

    if featured:
        lines.append("| Date | Company | Type | Industry | Headline |")
        lines.append("|---|---|---|---|---|")
        for a in featured:
            pub   = (a.get("published") or "")[:10]
            cos   = ", ".join(a.get("companies", []))
            deal  = a.get("deal_type", "")
            ind   = ", ".join(a.get("industries", []))[:30]
            title = a.get("title", "").replace("|", "·")[:80]
            url   = a.get("url", "")
            head  = f"[{title}]({url})" if url else title
            lines.append(f"| {pub} | {cos} | {deal} | {ind} | {head} |")
    else:
        lines.append("_No acquisition or investment signals found in this scan._")
    lines.append("")

    # ── Per-company deep dive ─────────────────────────────────────────────────
    lines.append("## Per-Company Deep Dive")
    lines.append("")
    for company in TRACKED_COMPANIES:
        arts = company_idx.get(company, [])
        if not arts:
            continue
        lines.append(f"### {company}")
        lines.append("")

        # Summarize deal types
        deal_counts: dict[str, int] = defaultdict(int)
        for a in arts:
            deal_counts[a.get("deal_type", "News")] += 1
        summary_parts = [f"{_emoji_deal(d)} {d}: {n}" for d, n in
                         sorted(deal_counts.items(), key=lambda x: -x[1])]
        lines.append(f"_{' · '.join(summary_parts)}_")
        lines.append("")

        # Top articles
        for a in arts[:5]:
            deal  = a.get("deal_type", "News")
            emoji = _emoji_deal(deal)
            ind   = ", ".join(a.get("industries", [])) or "General"
            title = a.get("title", "").replace("|", "·")
            url   = a.get("url", "")
            src   = a.get("source", "")
            head  = f"[{title}]({url})" if url and title else (title or "—")
            auto  = " ⚡_automation play_" if a.get("automation_play") else ""
            lines.append(f"- {emoji} **{ind}** | {head} _({src})_{auto}")
        lines.append("")

    # ── Footnote ──────────────────────────────────────────────────────────────
    lines.append("---")
    lines.append("")
    lines.append(
        "**Methodology.** Articles sourced from TechCrunch M&A, Reuters, The Verge, CNBC, "
        "Wired, Ars Technica, FinancialJuice, and FMP API. "
        "Company matching uses name/alias detection. "
        "Industry classification uses keyword matching across 15 sectors. "
        "Automation plays flagged when article contains AI transformation signals "
        "alongside a tracked company and a traditional industry."
    )
    lines.append("")
    return "\n".join(lines)


def save_report(articles: list[dict],
                ts: datetime | None = None,
                directory: str = "reports") -> str:
    ts = ts or datetime.now(_WIB)
    os.makedirs(directory, exist_ok=True)

    body  = render_report(articles, ts=ts)
    ts_wib = ts.astimezone(_WIB)
    fname = f"expansion_{ts_wib.strftime('%Y-%m-%d_%H%M')}.md"
    path  = os.path.join(directory, fname)
    with open(path, "w", encoding="utf-8") as f:
        f.write(body)
    print(f"[Expansion] Report saved → {path}")
    return path
