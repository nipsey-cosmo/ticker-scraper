#!/usr/bin/env python3
"""Record and bless the golden cases in backend/tests/golden. Backend interpreter:

    backend/.venv/bin/python scripts/golden.py record [case ...]   # hits the live sources
    backend/.venv/bin/python scripts/golden.py bless  [case ...]   # offline
    backend/.venv/bin/python scripts/golden.py diff   [case ...]   # offline

`record` asks every source once, as a normal refresh would, stores the raw
responses and blesses the result. Do it when a source has really changed.

`bless` replays the stored responses through the current code and rewrites
expected.json. Do it only when `diff` shows exactly the change you meant to
make, and say what changed in the commit: a re-bless that nobody read is how a
broken parser becomes the expected output.
"""

from __future__ import annotations

import difflib
import json
import os
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND))
os.chdir(BACKEND)
os.environ.update({"DSEEK": "", "STOCKY_SEC_CONTACT": "", "STOCKY_EMBED_MODEL": "",
                   "STOCKY_SENTIMENT": "vader", "STOCKY_SCRAPE_IMPERSONATE": ""})

from tests import goldens  # noqa: E402


def render(result: dict) -> str:
    return json.dumps(result, indent=1, ensure_ascii=False, sort_keys=True) + "\n"


def replay(case: str) -> tuple[str, list[str]]:
    frozen_at, cassette = goldens.load(case)
    with goldens.harness(cassette.replaying(), frozen_at):
        result = goldens.run(case)
    return render(result), cassette.misses


def summarise(case: str, result: dict) -> None:
    news = ", ".join(f"{k} {len(v)}" for k, v in sorted(result["news"].items()))
    prices = ", ".join(f"{k} {v['price'] if v else 'none'}" for k, v in result["prices"].items())
    print(f"{case}: {news}")
    print(f"{case}: kept {len(result['dedup']['kept'])}, dropped {result['dedup']['dropped']}")
    print(f"{case}: prices {prices}")


def record(case: str) -> None:
    from normalize import now_utc
    from services.http_client import scraper

    frozen_at = now_utc()
    cassette = goldens.Cassette()
    with goldens.harness(cassette.recording(scraper.get), frozen_at):
        goldens.run(case)
    goldens.save(case, frozen_at, cassette)
    failed = sum(1 for e in cassette.entries.values() if e is None or not 200 <= e["status"] < 300)
    size = (goldens.GOLDEN / case / "cassette.json.gz").stat().st_size
    print(f"{case}: recorded {len(cassette.entries)} responses ({failed} failed), {size / 1024:.0f} kB")
    bless(case)


def bless(case: str) -> None:
    text, misses = replay(case)
    if misses:
        raise SystemExit(f"{case}: the code asked for {len(misses)} URLs the cassette does not hold:\n  "
                         + "\n  ".join(misses[:10]))
    goldens.expected_path(case).write_text(text, encoding="utf-8")
    summarise(case, json.loads(text))


def diff(case: str) -> int:
    text, misses = replay(case)
    for miss in misses:
        print(f"{case}: not in cassette: {miss}")
    old = goldens.expected_path(case).read_text(encoding="utf-8")
    lines = list(difflib.unified_diff(old.splitlines(), text.splitlines(),
                                      f"{case}/expected.json", f"{case}/replayed", lineterm="", n=2))
    print("\n".join(lines) if lines else f"{case}: matches expected.json")
    return 1 if lines or misses else 0


def main() -> int:
    if len(sys.argv) < 2 or sys.argv[1] not in ("record", "bless", "diff"):
        print(__doc__)
        return 2
    cases = sys.argv[2:] or list(goldens.CASES)
    unknown = [c for c in cases if c not in goldens.CASES]
    if unknown:
        print(f"unknown case: {', '.join(unknown)}; known: {', '.join(goldens.CASES)}")
        return 2
    if sys.argv[1] == "diff":
        return max(diff(case) for case in cases)
    for case in cases:
        (record if sys.argv[1] == "record" else bless)(case)
    return 0


if __name__ == "__main__":
    sys.exit(main())
