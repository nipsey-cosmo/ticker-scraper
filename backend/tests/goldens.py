"""Golden cases: real source responses, recorded once and replayed offline.

A case is one stock. Its cassette holds every HTTP response the sources gave
for it at one moment, with the clock frozen at that moment. Replaying the
cassette through the real fetch, parse and dedup code must reproduce the
case's expected output exactly, so a parser or dedup change that alters what
the user would have seen shows up as a diff, not as a quieter feed.

    cassette.json.gz   what the sources sent (never edited by hand)
    expected.json      what the code made of it (re-blessed when a change is meant)

Recorded and blessed by scripts/golden.py; asserted by tests/test_golden.py.
"""
from __future__ import annotations

import gzip
import json
import sys
import threading
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

GOLDEN = Path(__file__).resolve().parent / "golden"

CASES = {
    "aapl": {"short_name": "AAPL", "company": "Apple Inc.", "yahoo_symbol": "AAPL", "exchange": "NMS"},
    "shel": {"short_name": "SHEL", "company": "Shell plc", "yahoo_symbol": "SHEL.L", "exchange": "LSE"},
}

ARTICLE_FIELDS = ("title", "url", "published_at", "source", "source_domain", "source_type",
                  "description", "image")
QUOTE_FIELDS = ("symbol", "exchange", "currency", "price", "previous_close", "change",
                "change_percent", "source")


def _key(url: str, params: dict | None) -> str:
    return json.dumps([url, sorted((params or {}).items())], default=str)


class Cassette:
    """Stands in for `scraper.get`: records live responses, or replays stored ones."""

    def __init__(self, entries: dict | None = None):
        self.entries: dict[str, dict | None] = entries or {}
        self.misses: list[str] = []
        self._lock = threading.Lock()

    def recording(self, real_get):
        def get(url, *, params=None, headers=None, cache=True, retries=None):
            response = real_get(url, params=params, headers=headers, cache=False, retries=retries)
            entry = None if response is None else {
                "url": response.url, "status": response.status, "text": response.text,
                "content_type": response.headers.get("content-type", ""),
            }
            with self._lock:
                self.entries[_key(url, params)] = entry
            return response
        return get

    def replaying(self):
        from services.http_client import Fetched

        def get(url, *, params=None, headers=None, cache=True, retries=None):
            key = _key(url, params)
            if key not in self.entries:
                with self._lock:
                    self.misses.append(key)
                return None
            entry = self.entries[key]
            if entry is None:
                return None
            return Fetched(url=entry["url"], status=entry["status"], text=entry["text"],
                           content=entry["text"].encode("utf-8"),
                           headers={"content-type": entry["content_type"]})
        return get


def load(case: str) -> tuple[datetime, Cassette]:
    data = json.loads(gzip.decompress((GOLDEN / case / "cassette.json.gz").read_bytes()))
    return datetime.fromisoformat(data["frozen_at"]), Cassette(data["entries"])


def save(case: str, frozen_at: datetime, cassette: Cassette, root: Path = GOLDEN) -> None:
    folder = root / case
    folder.mkdir(parents=True, exist_ok=True)
    payload = json.dumps({"frozen_at": frozen_at.isoformat(), "entries": cassette.entries},
                         sort_keys=True).encode()
    (folder / "cassette.json.gz").write_bytes(gzip.compress(payload, compresslevel=9, mtime=0))


def expected_path(case: str) -> Path:
    return GOLDEN / case / "expected.json"


@contextmanager
def harness(get, frozen_at: datetime | None):
    """Route every source through `get`, silence the yield log, empty the
    shared feed caches so each case stands alone, and freeze the clock in
    every module that imported `now_utc` by name."""
    from services import news
    from services.http_client import scraper
    from services.news import rns, sitemaps, wires

    undo = [(scraper, "get", scraper.__dict__.get("get")), (news, "_record", news._record)]
    feeds = (rns, sitemaps, wires)
    for module in feeds:
        module._cache = None
    scraper.get = get
    news._record = lambda found, skipped: None
    if frozen_at is not None:
        for module in list(sys.modules.values()):
            if getattr(module, "now_utc", None) is not None and getattr(module, "__file__", None):
                undo.append((module, "now_utc", module.now_utc))
                module.now_utc = lambda: frozen_at
    scraper.clear_cache()
    try:
        yield
    finally:
        for target, name, original in reversed(undo):
            if original is None:
                delattr(target, name)
            else:
                setattr(target, name, original)
        for module in feeds:
            module._cache = None
        scraper.clear_cache()


def _plain(value):
    return value.isoformat() if hasattr(value, "isoformat") else value


def run(case: str) -> dict:
    """Everything the code derives for one case. Call inside `harness`."""
    from services import dedup, news, prices

    spec = CASES[case]
    articles = news.collect(spec["short_name"], spec["company"], spec["yahoo_symbol"],
                            spec["exchange"], days=2)
    by_source: dict[str, list[dict]] = {}
    for article in articles:
        by_source.setdefault(article.get("source_type") or "?", []).append(
            {f: _plain(article.get(f)) for f in ARTICLE_FIELDS})

    prepared = dedup.prepare([dict(a) for a in articles], spec["short_name"], spec["company"],
                             aliases=news._alias_tuple(spec["yahoo_symbol"]))

    quotes = {}
    for name, fetch in (("yahoo", prices.from_yahoo), ("nasdaq", prices.from_nasdaq),
                        ("cnbc", prices.from_cnbc)):
        quote = fetch(spec["yahoo_symbol"])
        quotes[name] = None if quote is None else {
            **{f: quote.get(f) for f in QUOTE_FIELDS},
            "points": len(quote.get("points") or []),
            "last_point": (quote.get("points") or [None])[-1],
        }

    return json.loads(json.dumps({
        "news": by_source,
        "dedup": {
            "dropped": dict(sorted(prepared.dropped.items())),
            "kept": [{"title": r["title"], "url": r["url"], "source_domain": r["source_domain"],
                      "relevance": r["relevance"]} for r in prepared.rows],
        },
        "prices": quotes,
    }, default=str))
