"""
companies.py — Tracked big-tech companies and industry taxonomy.
"""
from __future__ import annotations

# ── Tracked companies ─────────────────────────────────────────────────────────
# ticker: None for private companies
TRACKED_COMPANIES: dict[str, dict] = {
    "Google":     {"ticker": "GOOGL", "aliases": ["Alphabet", "Google", "DeepMind", "Waymo", "Verily"]},
    "Microsoft":  {"ticker": "MSFT",  "aliases": ["Microsoft", "Azure", "LinkedIn", "GitHub", "Nuance"]},
    "Apple":      {"ticker": "AAPL",  "aliases": ["Apple"]},
    "Meta":       {"ticker": "META",  "aliases": ["Meta", "Facebook", "Instagram", "WhatsApp", "Oculus"]},
    "Amazon":     {"ticker": "AMZN",  "aliases": ["Amazon", "AWS", "Whole Foods", "MGM", "Twitch"]},
    "Nvidia":     {"ticker": "NVDA",  "aliases": ["Nvidia", "NVIDIA"]},
    "OpenAI":     {"ticker": None,    "aliases": ["OpenAI", "ChatGPT", "GPT"]},
    "Anthropic":  {"ticker": None,    "aliases": ["Anthropic", "Claude"]},
    "xAI":        {"ticker": None,    "aliases": ["xAI", "Grok", "X.AI"]},
    "Salesforce": {"ticker": "CRM",   "aliases": ["Salesforce", "Slack", "Tableau", "MuleSoft"]},
}

# ── Industry taxonomy ─────────────────────────────────────────────────────────
INDUSTRIES: dict[str, list[str]] = {
    "Healthcare":      ["hospital", "clinic", "pharma", "drug", "biotech", "medical", "health",
                        "genomic", "radiology", "pathology", "EMR", "EHR", "patient", "FDA",
                        "therapeutics", "diagnostics", "surgery", "mental health"],
    "Energy":          ["energy", "oil", "gas", "solar", "wind", "nuclear", "grid", "utility",
                        "power plant", "clean energy", "battery", "EV", "carbon", "climate"],
    "Defense":         ["defense", "military", "weapon", "drone", "surveillance", "cybersecurity",
                        "intelligence", "Pentagon", "NATO", "aerospace", "satellite", "radar"],
    "Real Estate":     ["real estate", "property", "housing", "mortgage", "REIT", "commercial real",
                        "PropTech", "construction", "smart building", "facility"],
    "Logistics":       ["logistics", "supply chain", "warehouse", "shipping", "freight", "delivery",
                        "trucking", "last-mile", "fulfillment", "cargo", "port", "inventory"],
    "Finance":         ["bank", "finance", "fintech", "insurance", "lending", "credit", "payment",
                        "wealth management", "trading", "hedge fund", "private equity", "asset management"],
    "Manufacturing":   ["manufacturing", "factory", "industrial", "automation", "robotics", "CNC",
                        "semiconductor fab", "assembly", "production", "plant", "machinery"],
    "Media":           ["media", "entertainment", "studio", "streaming", "gaming", "music",
                        "publishing", "podcast", "news", "content", "film", "TV", "sports rights"],
    "Retail":          ["retail", "e-commerce", "grocery", "consumer", "brand", "marketplace",
                        "fashion", "store", "POS", "checkout"],
    "Education":       ["education", "edtech", "university", "school", "learning", "training",
                        "online course", "tutoring", "curriculum", "academic"],
    "Legal":           ["legal", "law firm", "compliance", "regulatory", "contract", "IP",
                        "patent", "litigation", "e-discovery"],
    "Agriculture":     ["agriculture", "farming", "agtech", "crop", "fertilizer", "irrigation",
                        "food production", "livestock", "precision farming"],
    "Transportation":  ["transportation", "autonomous vehicle", "self-driving", "ride-sharing",
                        "aviation", "EV fleet", "urban mobility", "traffic"],
    "Telecom":         ["telecom", "5G", "6G", "fiber", "broadband", "ISP", "network infrastructure",
                        "wireless", "spectrum", "satellite internet"],
    "Government":      ["government", "public sector", "smart city", "GovTech", "municipal",
                        "federal contract", "census", "public safety"],
}

# ── Deal type keywords ────────────────────────────────────────────────────────
DEAL_TYPES: dict[str, list[str]] = {
    "Acquisition":  ["acquir", "bought", "purchase", "takeover", "merger", "deal closed",
                     "completed acquisition", "buys"],
    "Investment":   ["invest", "fund", "stake", "round", "valuation", "backed", "Series",
                     "minority stake", "equity stake", "venture", "private equity"],
    "Partnership":  ["partner", "collaborat", "joint venture", "JV", "alliance", "agreement",
                     "strategic deal", "memorandum"],
    "Expansion":    ["expand", "launch", "enter", "new market", "new vertical", "new division",
                     "new business", "diversif", "pivot", "move into"],
    "Hiring":       ["hire", "talent", "poach", "recruit", "team", "headcount", "executive"],
}

# Tickers list for FMP API queries (public companies only)
PUBLIC_TICKERS = [v["ticker"] for v in TRACKED_COMPANIES.values() if v["ticker"]]
