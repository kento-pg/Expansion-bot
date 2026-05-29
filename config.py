import os
from dotenv import load_dotenv

load_dotenv()

FMP_API_KEY = os.getenv("FMP_API_KEY", "")
FMP_BASE_URL = "https://financialmodelingprep.com/api/v3"

CACHE_DIR = "data/cache"
CACHE_TTL_HOURS = 24

IDX_BASE_URL = "https://www.idx.co.id"
IDX_API_URL  = "https://www.idx.co.id/primary"

REQUEST_TIMEOUT = 15
REQUEST_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
    "Accept": "application/json, text/html,*/*",
}

# Scoring weights (must sum to 1.0)
SCORE_WEIGHTS = {
    "valuation":     0.20,
    "profitability": 0.25,
    "growth":        0.20,
    "solvency":      0.15,
    "fraud":         0.10,
    "qualitative":   0.10,   # management + moat + earnings quality
}

# Fraud thresholds
BENEISH_M_THRESHOLD = -1.78   # above this = manipulation risk
SLOAN_ACCRUAL_FLAG  = 0.05    # >5% of assets = earnings quality risk

# Altman Z-Score zones
ALTMAN_SAFE_ZONE     = 2.99
ALTMAN_DISTRESS_ZONE = 1.81
