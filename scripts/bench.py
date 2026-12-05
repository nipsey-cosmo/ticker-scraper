#!/usr/bin/env python3
"""Offline benchmarks for the gate. Run with the backend interpreter:

    backend/.venv/bin/python scripts/bench.py [--db DSN]

Prints one JSON object. Nothing here touches the network, so the numbers move
only when the code does. With `--db` it also wipes the named test database,
ingests a seeded batch through the real dedup and insert path, and times the
API routes the dashboard calls. Never point `--db` at the real database.

Timings are reported in milliseconds and as a ratio to a fixed pure-Python
calibration loop timed in the same process. The gate budgets the ratio, not the
milliseconds, so a slower or busier machine does not read as a regression.
"""

from __future__ import annotations

import hashlib
import json
import os
import random
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent / "backend"
LAZY_ONLY = ("torch", "transformers", "sentence_transformers", "openai", "curl_cffi")
ROUNDS = 7
MIN_BODY_BYTES = 2000

IMPORT_PROBE = """
import json, resource, sys, time
start = time.perf_counter()
import main
elapsed = (time.perf_counter() - start) * 1000
rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
rss_mb = rss / (1024 * 1024) if sys.platform == "darwin" else rss / 1024
lazy = json.loads(sys.argv[1])
print(json.dumps({
    "import_ms": elapsed,
    "rss_mb": rss_mb,
    "loaded_eagerly": sorted(m for m in lazy if m in sys.modules),
}))
"""


def best_ms(fn, rounds: int = ROUNDS) -> float:
    best = float("inf")
    for _ in range(rounds):
        start = time.perf_counter()
        fn()
        best = min(best, time.perf_counter() - start)
    return best * 1000


def calibration() -> None:
    digest = b"stocky"
    for _ in range(40_000):
        digest = hashlib.sha256(digest).digest()
    values = [(i * 7919) % 10007 for i in range(60_000)]
    values.sort()
    sum(v * v for v in values)


SUBJECTS = [
    "beats quarterly revenue estimates", "unveils new chip for data centres",
    "faces antitrust probe in Europe", "raises dividend after record year",
    "cuts jobs in services division", "wins appeal over patent dispute",
    "delays headset launch to next year", "expands buyback programme",
    "warns on supply constraints", "signs cloud deal with major bank",
    "opens new stores across India", "shares slide after downgrade",
    "settles lawsuit with developers", "reports record services growth",
    "names new finance chief", "plans factory investment in Texas",
]
OUTLETS = [
    ("Reuters", "reuters.com"), ("Bloomberg", "bloomberg.com"),
    ("CNBC", "cnbc.com"), ("MarketWatch", "marketwatch.com"),
    ("Benzinga", "benzinga.com"), ("Motley Fool", "fool.com"),
]
SOURCE_TYPES = ["GOOGLE_NEWS", "YAHOO", "BING", "FINVIZ", "NASDAQ"]


def synthetic_articles(company: str = "Apple", stories: int = 150, copies: int = 4) -> list[dict]:
    """600 articles: 150 stories, each carried by four outlets with small
    headline edits. Seeded, so every run dedupes the same batch."""
    rng = random.Random(20261205)
    now = datetime.now(timezone.utc)
    out = []
    for s in range(stories):
        subject = SUBJECTS[s % len(SUBJECTS)]
        base = f"{company} {subject} in {2000 + s} update {rng.randrange(10_000)}"
        when = now - timedelta(hours=rng.randrange(1, 24 * 20))
        for c in range(copies):
            outlet, domain = OUTLETS[(s + c) % len(OUTLETS)]
            title = base if c == 0 else f"{base} - {outlet}"
            if c == 2:
                title = title.replace(company, f"{company} Inc")
            out.append({
                "title": title,
                "url": f"https://{domain}/markets/{company.lower()}-{s}-{c}?utm_source=feed",
                "published_at": when + timedelta(minutes=7 * c),
                "description": f"{base}. Analysts weigh in." if c % 2 else None,
                "image": f"https://{domain}/img/{s}.jpg" if c == 1 else None,
                "source": outlet,
                "source_domain": domain,
                "source_type": SOURCE_TYPES[(s + c) % len(SOURCE_TYPES)],
            })
    rng.shuffle(out)
    return out


def import_probe() -> dict:
    env = {**os.environ, "DSEEK": "", "STOCKY_SEC_CONTACT": "", "STOCKY_EMBED_MODEL": "",
           "STOCKY_SENTIMENT": "vader", "STOCKY_SCRAPE_IMPERSONATE": ""}
    best: dict | None = None
    for _ in range(3):
        proc = subprocess.run(
            [sys.executable, "-c", IMPORT_PROBE, json.dumps(LAZY_ONLY)],
            cwd=BACKEND, env=env, capture_output=True, text=True,
        )
        if proc.returncode != 0:
            raise SystemExit(f"importing main failed:\n{proc.stderr}")
        result = json.loads(proc.stdout.strip().splitlines()[-1])
        if best is None or result["import_ms"] < best["import_ms"]:
            best = result
    return best


COMPANIES = [("AAPL", "Apple"), ("MSFT", "Microsoft"), ("NVDA", "Nvidia")]
ROUTES = {
    "api_news_feed": "/news?days=30",
    "api_news_trending": "/news/trending",
    "api_prices": "/stocks/AAPL/prices?days=365",
    "api_stock_graph": "/graphs/stock/AAPL",
}


def db_bench(dsn: str, cal: float) -> dict:
    """Ingest three stocks into an empty database, then time the read routes."""
    import settings
    settings.DB_DSN = dsn
    settings.SEED_ON_START = False

    import db
    import jobs
    import main as app_module
    from fastapi.testclient import TestClient
    from services import dedup, prices

    jobs.catch_up = lambda: {"backfilled": []}
    jobs.backfill_stock = lambda *a, **kw: {"skipped": "bench"}
    prices.refresh_stock = lambda *a, **kw: None

    db.create_tables()
    with db.get_connection() as conn:
        tables = [r["tablename"] if isinstance(r, dict) else r[0] for r in conn.execute(
            "SELECT tablename FROM pg_tables WHERE schemaname = current_schema()").fetchall()]
        conn.execute(f"TRUNCATE {', '.join(tables)} RESTART IDENTITY CASCADE")

    db.stocks.bulk_upsert_stocks([
        {"shortName": symbol, "name": name, "type": "STOCK", "currencyCode": "USD"}
        for symbol, name in COMPANIES
    ])
    now = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    ingest = float("inf")
    for symbol, name in COMPANIES:
        db.stocks.set_resolution(symbol, symbol, "NMS", "USD")
        db.watchlist.add(symbol)
        db.prices.upsert_points(symbol, [
            {"ts": (now - timedelta(days=d)).isoformat(), "close": 100 + (d * 37 % 23),
             "open": 100 + (d * 31 % 23), "high": 125, "low": 95, "volume": 1_000_000 + d}
            for d in range(365)
        ])
        batch = synthetic_articles(name)
        start = time.perf_counter()
        prepared = dedup.prepare(batch, symbol, name,
                                 existing=db.news.get_recent_fingerprints(symbol),
                                 aliases=(symbol,))
        db.news.insert_news_many(prepared.rows)
        ingest = min(ingest, (time.perf_counter() - start) * 1000)

    out = {"ingest_600_ms": round(ingest, 2), "ingest_600_ratio": round(ingest / cal, 3)}
    with TestClient(app_module.app) as client:
        for key, path in ROUTES.items():
            response = client.get(path)
            if response.status_code != 200:
                raise SystemExit(f"{path} answered {response.status_code}: {response.text[:300]}")
            if len(response.content) < MIN_BODY_BYTES:
                raise SystemExit(f"{path} returned {len(response.content)} bytes; the seed data is not reaching it")
            ms = best_ms(lambda: client.get(path), rounds=15)
            out[f"{key}_ms"] = round(ms, 2)
            out[f"{key}_ratio"] = round(ms / cal, 3)
    return out


def main() -> int:
    dsn = sys.argv[2] if len(sys.argv) == 3 and sys.argv[1] == "--db" else None
    if len(sys.argv) > 1 and dsn is None:
        print(__doc__)
        return 2
    sys.path.insert(0, str(BACKEND))
    os.chdir(BACKEND)
    os.environ.update({"DSEEK": "", "STOCKY_EMBED_MODEL": "", "STOCKY_SENTIMENT": "vader"})

    from services import dedup, sentiment_service

    articles = synthetic_articles()
    titles = [a["title"] for a in articles]

    prepared = dedup.prepare(list(articles), "AAPL", "Apple", aliases=("AAPL",))
    sentiment_service.score_many(titles[:5])

    cal = best_ms(calibration)
    dedup_ms = best_ms(lambda: dedup.prepare(list(articles), "AAPL", "Apple", aliases=("AAPL",)))
    sentiment_ms = best_ms(lambda: sentiment_service.score_many(titles))
    probe = import_probe()

    extra = db_bench(dsn, cal) if dsn else {}

    print(json.dumps({
        **extra,
        "calibration_ms": round(cal, 2),
        "dedup_600_ms": round(dedup_ms, 2),
        "dedup_600_ratio": round(dedup_ms / cal, 3),
        "dedup_600_kept": len(prepared.rows),
        "sentiment_600_ms": round(sentiment_ms, 2),
        "sentiment_600_ratio": round(sentiment_ms / cal, 3),
        "import_ms": round(probe["import_ms"], 1),
        "import_ratio": round(probe["import_ms"] / cal, 3),
        "idle_rss_mb": round(probe["rss_mb"], 1),
        "loaded_eagerly": probe["loaded_eagerly"],
    }))
    return 0


if __name__ == "__main__":
    sys.exit(main())
