"""Accuracy against recorded reality. See tests/goldens.py for how cases work.

Three kinds of assertion, in falling order of how freely they may change:

* **Replay** equals expected.json. A deliberate parser or dedup change re-blesses
  it (`scripts/golden.py bless`) after `diff` shows only the intended change.
* **Invariants** hold whatever the expected file says: every source that
  answered still yields well-formed articles, the price sources agree, and the
  feed never shows one URL twice. A bless cannot paper over these.
* **Labelled pairs** in golden/dedup_pairs.json are real headline pairs judged
  by a person as the same story or not. Recall may only rise and false merges
  only fall; the floors live beside the labels.
"""
from __future__ import annotations

import json
from datetime import datetime

import pytest

from services import dedup
from tests import goldens

PRICE_AGREEMENT = 0.005
PAIRS = json.loads((goldens.GOLDEN / "dedup_pairs.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module", params=sorted(goldens.CASES))
def replayed(request):
    case = request.param
    frozen_at, cassette = goldens.load(case)
    with goldens.harness(cassette.replaying(), frozen_at):
        result = goldens.run(case)
    expected = json.loads(goldens.expected_path(case).read_text(encoding="utf-8"))
    return case, result, expected, cassette.misses


def test_replay_asks_only_for_recorded_urls(replayed):
    case, _, _, misses = replayed
    assert not misses, (
        f"{case}: the code requested URLs the cassette does not hold. If a source's "
        f"address really changed, re-record with scripts/golden.py record: {misses[:5]}"
    )


def test_each_source_parses_as_recorded(replayed):
    case, result, expected, _ = replayed
    assert sorted(result["news"]) == sorted(expected["news"]), f"{case}: the set of sources changed"
    for source, articles in expected["news"].items():
        got = result["news"][source]
        assert len(got) == len(articles), f"{case}/{source}: {len(got)} articles, expected {len(articles)}"
        for index, (mine, theirs) in enumerate(zip(got, articles)):
            assert mine == theirs, f"{case}/{source} article {index} differs"


def test_dedup_keeps_and_drops_as_recorded(replayed):
    case, result, expected, _ = replayed
    assert result["dedup"]["dropped"] == expected["dedup"]["dropped"], f"{case}: drop counts moved"
    kept, was = ([r["url"] for r in side["dedup"]["kept"]] for side in (result, expected))
    assert sorted(set(was) - set(kept)) == [], f"{case}: articles no longer kept"
    assert sorted(set(kept) - set(was)) == [], f"{case}: articles newly kept"
    assert result["dedup"]["kept"] == expected["dedup"]["kept"], f"{case}: kept rows changed order or detail"


def test_prices_parse_as_recorded(replayed):
    case, result, expected, _ = replayed
    assert result["prices"] == expected["prices"], f"{case}: a price source parsed differently"


def test_every_article_is_well_formed(replayed):
    case, result, _, _ = replayed
    assert result["news"], f"{case}: no source produced anything"
    for source, articles in result["news"].items():
        for article in articles:
            where = f"{case}/{source}: {article.get('title')!r}"
            assert (article["title"] or "").strip(), f"{where} has no title"
            assert article["url"].startswith(("http://", "https://")), f"{where} has a bad url"
            assert article["source_domain"], f"{where} has no source domain"
            assert article["source_type"] == source, f"{where} is filed under the wrong source"
            assert article["published_at"], f"{where} has no timestamp"
            datetime.fromisoformat(article["published_at"])


def test_the_feed_never_repeats_a_url(replayed):
    case, result, _, _ = replayed
    urls = [row["url"] for row in result["dedup"]["kept"]]
    assert len(urls) == len(set(urls)), f"{case}: a URL is kept twice"


def test_price_sources_agree(replayed):
    case, result, _, _ = replayed
    prices = {name: quote["price"] for name, quote in result["prices"].items() if quote}
    assert len(prices) >= 2, f"{case}: fewer than two price sources answered: {prices}"
    low, high = min(prices.values()), max(prices.values())
    assert (high - low) / low <= PRICE_AGREEMENT, f"{case}: price sources disagree: {prices}"


def _article(case: str, title: str) -> dict:
    expected = json.loads(goldens.expected_path(case).read_text(encoding="utf-8"))
    for articles in expected["news"].values():
        for article in articles:
            if article["title"] == title:
                normalised = dedup._normalise(dict(article), goldens.CASES[case]["short_name"])
                assert normalised is not None, f"{title!r} no longer normalises"
                return normalised
    raise AssertionError(f"labelled headline is not in the {case} case: {title!r}")


def _merged(pairs: list) -> list[bool]:
    return [dedup.same_story(_article(case, a), _article(case, b)) for case, a, b in pairs]


def test_dedup_recall_on_labelled_duplicates():
    merged = _merged(PAIRS["same"])
    recall = sum(merged) / len(merged)
    missed = [pair[1:] for pair, hit in zip(PAIRS["same"], merged) if not hit]
    assert recall >= PAIRS["floors"]["recall"], (
        f"dedup recall fell to {recall:.2f} (floor {PAIRS['floors']['recall']}); "
        f"same-story pairs now kept apart include {missed[:3]}"
    )


def test_dedup_does_not_merge_labelled_distinct_stories():
    merged = _merged(PAIRS["different"])
    wrong = [pair[1:] for pair, hit in zip(PAIRS["different"], merged) if hit]
    assert len(wrong) <= PAIRS["floors"]["max_false_merges"], (
        f"{len(wrong)} distinct stories merged (ceiling {PAIRS['floors']['max_false_merges']}): {wrong}"
    )
