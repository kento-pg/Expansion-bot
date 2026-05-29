"""
classifier.py — Tag each article with company, industry, deal type, and automation angle.
"""
from __future__ import annotations

from src.expansion.companies import DEAL_TYPES, INDUSTRIES, TRACKED_COMPANIES

# Phrases that signal "buying traditional industry for automation"
_AUTOMATION_SIGNALS = [
    "automat", "replac", "ai-power", "ai powered", "transform",
    "traditional", "legacy", "disrupt", "efficiency", "workflow",
    "generative ai", "llm", "machine learning", "autonomous",
    "labor", "workforce", "white-collar", "blue-collar", "jobs",
    "private equity", "acquire traditional", "old industry",
]


def _match_companies(text: str) -> list[str]:
    tl = text.lower()
    matched = []
    for company, meta in TRACKED_COMPANIES.items():
        for alias in meta["aliases"]:
            if alias.lower() in tl:
                matched.append(company)
                break
    return matched


def _match_industries(text: str) -> list[str]:
    tl = text.lower()
    matched = []
    for industry, keywords in INDUSTRIES.items():
        if any(kw.lower() in tl for kw in keywords):
            matched.append(industry)
    return matched


def _match_deal_type(text: str) -> str:
    tl = text.lower()
    for deal_type, keywords in DEAL_TYPES.items():
        if any(kw.lower() in tl for kw in keywords):
            return deal_type
    return "News"


def _is_automation_play(text: str) -> bool:
    tl = text.lower()
    return any(sig in tl for sig in _AUTOMATION_SIGNALS)


def classify(article: dict) -> dict:
    """Enrich article with companies, industries, deal_type, automation_play."""
    text = f"{article.get('title', '')} {article.get('summary', '')}"

    companies      = _match_companies(text)
    industries     = _match_industries(text)
    deal_type      = _match_deal_type(text)
    automation     = _is_automation_play(text)

    return {
        **article,
        "companies":       companies,
        "industries":      industries,
        "deal_type":       deal_type,
        "automation_play": automation,
    }


def classify_all(articles: list[dict]) -> list[dict]:
    """Classify and filter — keep only articles relevant to tracked companies."""
    classified = [classify(a) for a in articles]
    relevant   = [a for a in classified if a["companies"]]
    print(f"[Expansion] Relevant articles (matched company): {len(relevant)}/{len(articles)}")
    return relevant
