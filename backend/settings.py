"""All configuration in one place, env-driven, with defaults that work out of the box.

Single-user local tool: no auth, no paid API keys required. The only optional
key is DSEEK (DeepSeek, for AI summaries); STOCKY_SEC_CONTACT is an email, not
a credential. Everything else is scraped from public endpoints.
"""
import os
from pathlib import Path
from urllib.parse import urlsplit

from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).parent


def _flag(name: str, default: bool) -> bool:
    return os.getenv(name, str(default)).strip().lower() in ("1", "true", "yes", "on")


def _int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, "").strip() or default)
    except ValueError:
        return default


def _float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, "").strip() or default)
    except ValueError:
        return default


DB_DSN = os.getenv("STOCKY_DB_DSN") or "postgresql://postgres@localhost:5432/stocky"
DB_POOL_SIZE = _int("STOCKY_DB_POOL_SIZE", 10)


def db_label() -> str:
    """host/dbname for /health — never the password."""
    parts = urlsplit(DB_DSN)
    return f"{parts.hostname or 'localhost'}/{parts.path.lstrip('/') or '?'}"

# WORKAROUND: see ADR-0002
HOST = os.getenv("STOCKY_HOST", "127.0.0.1")
PORT = _int("STOCKY_PORT", 5000)

# WORKAROUND: see ADR-0002
CORS_ORIGINS = [
    o.strip()
    for o in os.getenv(
        "STOCKY_CORS_ORIGINS",
        "http://localhost:8080,http://127.0.0.1:8080,"
        "http://localhost:5173,http://127.0.0.1:5173,"
        "http://localhost:3000,http://127.0.0.1:3000,"
        # WORKAROUND: see ADR-0002
        "http://localhost:4173,http://127.0.0.1:4173",
    ).split(",")
    if o.strip()
]

BACKFILL_DAYS = _int("STOCKY_BACKFILL_DAYS", 30)
QUOTE_REFRESH_MINUTES = _int("STOCKY_QUOTE_REFRESH_MINUTES", 1)
PRICE_REFRESH_OPEN_MINUTES = _int("STOCKY_PRICE_REFRESH_OPEN_MINUTES", 5)
PRICE_REFRESH_MINUTES = _int("STOCKY_PRICE_REFRESH_MINUTES", 60)
NEWS_REFRESH_MINUTES = _int("STOCKY_NEWS_REFRESH_MINUTES", 60)
NEWS_FAST_MINUTES = _int("STOCKY_NEWS_FAST_MINUTES", 2)
QUOTE_STALE_MINUTES = _int("STOCKY_QUOTE_STALE_MINUTES", 15)
NEWS_RETENTION_DAYS = _int("STOCKY_NEWS_RETENTION_DAYS", 120)

SCRAPE_TIMEOUT = _float("STOCKY_SCRAPE_TIMEOUT", 12.0)
SCRAPE_MAX_RETRIES = _int("STOCKY_SCRAPE_MAX_RETRIES", 3)
SCRAPE_CONCURRENCY = _int("STOCKY_SCRAPE_CONCURRENCY", 8)
SCRAPE_CACHE_TTL = _float("STOCKY_SCRAPE_CACHE_TTL", 300.0)
FETCH_ARTICLE_IMAGES = _flag("STOCKY_FETCH_ARTICLE_IMAGES", True)
SEED_ON_START = _flag("STOCKY_SEED_ON_START", True)
IMAGE_FETCH_LIMIT = _int("STOCKY_IMAGE_FETCH_LIMIT", 12)
EXTRACT_ARTICLE_BODIES = _flag("STOCKY_EXTRACT_ARTICLE_BODIES", True)
BODY_FETCH_LIMIT = _int("STOCKY_BODY_FETCH_LIMIT", 8)

SENTIMENT_BACKEND = os.getenv("STOCKY_SENTIMENT", "vader").strip().lower()

EMBED_MODEL = os.getenv("STOCKY_EMBED_MODEL", "").strip()

# WORKAROUND: see ADR-0004
EMBED_SIMILARITY = _float("STOCKY_EMBED_SIMILARITY", 0.82)

SCRAPE_IMPERSONATE = os.getenv("STOCKY_SCRAPE_IMPERSONATE", "").strip()

# WORKAROUND: see ADR-0005
SEC_CONTACT = (os.getenv("STOCKY_SEC_CONTACT") or "").strip() or None
SEC_USER_AGENT = f"stocky/0.2 ({SEC_CONTACT})" if SEC_CONTACT else ""


def sec_enabled() -> bool:
    return bool(SEC_CONTACT)

DEEPSEEK_KEY = os.getenv("DSEEK") or None
DEEPSEEK_BASE_URL = os.getenv("STOCKY_DEEPSEEK_URL", "https://api.deepseek.com")
# WORKAROUND: see ADR-0006
DEEPSEEK_MODEL = os.getenv("STOCKY_DEEPSEEK_MODEL", "deepseek-v4-flash")


def ai_enabled() -> bool:
    return bool(DEEPSEEK_KEY)
