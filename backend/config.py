"""
Configuration module for the Stock Analyst application.
Loads environment variables and provides centralized settings.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env file from project root
PROJECT_ROOT = Path(__file__).parent.parent
load_dotenv(PROJECT_ROOT / ".env")

# ─── OpenAI ───────────────────────────────────────────────
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")

# Model configuration — GPT-5.4 for strategist, GPT-5.4-mini for extraction
MODEL_STRATEGIST = "gpt-5.4"           # Master Portfolio Strategist
MODEL_EXTRACTION = "gpt-5.4-mini"      # All specialist / data-extraction agents

# ─── Financial Modeling Prep ──────────────────────────────
FMP_API_KEY = os.getenv("FMP_API_KEY", "")
FMP_BASE_URL = "https://financialmodelingprep.com/api/v3"

# ─── Application ──────────────────────────────────────────
APP_HOST = os.getenv("APP_HOST", "0.0.0.0")
APP_PORT = int(os.getenv("APP_PORT", "8000"))
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

# ─── Paths ────────────────────────────────────────────────
DATA_DIR = PROJECT_ROOT / "data"
CACHE_DB_PATH = DATA_DIR / "cache.db"
PROMPTS_DIR = Path(__file__).parent / "prompts"
FRONTEND_DIR = PROJECT_ROOT / "frontend"

# ─── Cache TTLs (seconds) ────────────────────────────────
CACHE_TTL_PRICE = 3600           # 1 hour for price data
CACHE_TTL_FUNDAMENTALS = 86400   # 24 hours for fundamentals
CACHE_TTL_NEWS = 1800            # 30 minutes for news
CACHE_TTL_MACRO = 7200           # 2 hours for macro data
