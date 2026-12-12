# ADR-0007: HTTP client: rate limiting, caching, retries, failure containment

- Status: accepted
- Date: 2026-12-05
- Code: `backend/services/http_client.py` (`_HOST_RATES`, `_BURST_SECONDS`, `_build_client`, `get`, `_acquire`, `_headers`, `_cache_put`, `_retry_after`, `close`), `backend/build_catalogue.py` (`main`, `load_progress`, `resolve_one`), `backend/services/yahoo.py` (`_INTRADAY`, `spark`), `backend/services/news/wires.py` (`_TTL`), `backend/services/news/rns.py` (`_TTL`), `backend/services/news/sitemaps.py` (`_TTL`), `backend/services/news/__init__.py` (`_record`, `refresh`), `backend/services/news/extract.py` (`extract_body`), `backend/services/prices.py` (`refresh_watchlist`, `refresh_watchlist_intraday`), `backend/tests/test_http_client.py` (`TestConditionalGet`, `TestAdaptiveRate`)

## Context

Every third party the app talks to goes through one client,
`backend/services/http_client.py` `Scraper`, so rate limiting, retries,
backoff, caching and failure isolation are decided once. Hosts differ a lot in
what they tolerate, some publish a hard limit, and the client is driven from
several thread pools at once (prices, news, the catalogue sweep). A refresh
touches dozens of sources; any one of them can be down, slow, throttling or
returning garbage at any time.

## Decision

### Per-host adaptive rates (`_HOST_RATES`)

Each host has a starting rate and a ceiling, in requests per second. A host
starts at its starting rate, ratchets up by `_PROBE_FACTOR` after
`_PROBE_AFTER` clean answers, and halves on a throttle status, down to a
floor (`_MIN_RATE`). Yahoo's JSON endpoints tolerate a lot; Google News
throttles a scraped RSS search sooner, so it starts lower.

Where a host publishes a limit we honour it as a hard ceiling rather than
probing up into it. SEC's fair-access policy states 10 req/s across all its
hosts *combined*, so `www.sec.gov` and `data.sec.gov` are each capped at 4/s
(starting at 2/s) to share that budget rather than each claiming it.

`apewisdom.io` is one call an hour for the whole watchlist. It never needs
headroom, so it sits at 0.5/s with a 2/s ceiling.

### Slot scheduling, not a token bucket (`_acquire`, `_BURST_SECONDS`)

`_acquire` reserves a slot on a per-host cursor under the lock and sleeps
outside it, so N threads take N distinct slots. `_BURST_SECONDS` (1.0) is how
far behind "now" the cursor may start, i.e. how much of an idle host's unused
capacity is still spendable at once. It preserves the burst the old token
bucket allowed.

There is no jitter: it only existed to desynchronise lockstep waiters, which
distinct slots now prevent by construction. The old code gave three
concurrent waiters `[1.0, 1.0, 1.0]`, all landing on the same instant
(`test_concurrent_waiters_reserve_distinct_slots`: now two go on the burst
allowance and the rest queue a second apart). At 2/s, one burst second is
spendable up front (3 slots: -1.0s, -0.5s, now), then every request waits out
its own 0.5s slot (`test_limiter_paces_sustained_requests`, which pins
`rate = max_rate = 2.0` so the probe can't confuse the pacing).

After the sleep, `_acquire` re-checks the circuit: a queue of waiters must not
all land on a host that started refusing while they slept.

### Throttles, retries and the breaker (`get`, `_retry_after`)

Repeated throttling compounds the backoff: three halvings would reach
`before/8`, but the floor clamps it (`test_repeated_throttling_compounds_the_backoff`).

`Retry-After` is obeyed but capped at 120 seconds: past that we'd rather fail
over to another source than hold a refresh.

A 404 is a real answer, not evidence we can go faster. `get` calls
`_on_success(probe=False)` for non-2xx final answers: it clears the failure
run without counting toward a rate increase. Letting 404s count made
miss-heavy traffic (`symbols.resolve` tries up to four candidates by design)
probe every host up to its ceiling. The check is on the status code directly
(`200 <= status < 300`), because the property is `is_success` on httpx and
`ok` on curl_cffi, and this way neither name has to be true.

`get` returns `None` both for a host that refused every try and for one that
never answered, because callers treat the two the same. `stats()` keeps them
apart as `last_status`: the host's last HTTP status, or `None` when the last
try got no answer. `/health` shows it, and the live canary reads it to report
a block as a block (ADR-0028).

### HTTP/1.1 only (`_build_client`)

`http2=False`. Under threads h2 multiplexes every request onto one connection
whose hpack dynamic table is a deque mutated without a lock, which raises
"deque mutated during iteration" mid-sweep. No host here needs h2 and nothing
reads `response.http_version`; keep-alive still reuses connections, and the
pool then has no shared per-connection state to corrupt.

### Response cache and conditional GET (`get`, `_headers`, `_cache_put`)

A short-lived response cache (`SCRAPE_CACHE_TTL`, 300 s) means several
scrapers wanting the same feed in one refresh cost one request. Entries
outlive their freshness so their `ETag` / `Last-Modified` can go back out as
`If-None-Match` / `If-Modified-Since`.

- **304 is a clean answer.** The feed is unchanged, so the copy we already
  hold *is* the answer: the cheapest possible poll, no body crosses the wire,
  and a clean signal for the limiter (the host answered, it simply had nothing
  new to send). `test_304_is_a_clean_answer_not_a_failure` sends nine clean
  304s past `_PROBE_AFTER`: they count as headroom evidence.
- **Evicted entry.** If the entry has since been evicted there is no body to
  hand back, so `get` falls through and the caller gets a non-ok 304, which
  reads as "this source had nothing" like any other miss.
- **Validators go last** in `_headers`, so a caller can never accidentally
  clobber a validator with a stale one of its own.
- **Bounded store.** Because entries outlive their freshness, `_cache_put` is
  a bounded store rather than a 5-minute cache. Past 1024 entries it clears
  wholesale; that costs one uncached cycle and then rebuilds. Swap for LRU
  eviction if that ever shows up in a profile. The realistic population is
  sources x watchlist, a few hundred, so the cap is a backstop and not a
  working limit.

### Callers that must bypass or tune the cache

- `backend/services/yahoo.py` `_INTRADAY` (`1m`, `2m`, `5m`, `15m`): intervals
  fine enough that a cached response would be served as live, so they are
  fetched with `cache=False`.
- Shared index pages have their own TTLs matched to the lane that reads them:
  - `news/rns.py` `_TTL` = `NEWS_REFRESH_MINUTES`: one index page serves every
    stock, so the cache is what stops a twenty-stock watchlist pulling the same
    page twenty times.
  - `news/sitemaps.py` `_TTL` = `NEWS_REFRESH_MINUTES`: one file per publisher
    serves every stock.
  - `news/wires.py` `_TTL` = `NEWS_FAST_MINUTES`: shorter and a single sweep
    would refetch halfway through, longer and the lane would be serving the
    previous tick.

### The catalogue sweep pins its own rate (`backend/build_catalogue.py` `main`)

The sweep pins both Yahoo hosts to `--rate` (default 1.0/s) at start *and*
ceiling. Capping only the ceiling would leave Yahoo starting at 4/s and coming
down only via a throttle, the exact event this exists to avoid. It must happen
before the first request, since `_state` reads `_HOST_RATES` once per host.

### Failure containment

One failing thing must never fail the whole job:

- `prices.refresh_watchlist` and `refresh_watchlist_intraday`: one bad symbol
  must not stall the rest.
- `yahoo.spark`: a failed chunk costs only that chunk.
- `build_catalogue.resolve_one`: one bad row must not stop the sweep.
  `load_progress` skips a half-written line from a hard kill.
- `news/__init__.py` `_record`: source-yield telemetry must never fail a
  scrape.
- `news/__init__.py` `refresh`: same containment as a source failing in
  `collect()`. A dead LLM degrades the refresh to "articles stored, nothing
  judged"; it does not fail it.
- `news/extract.py` `extract_body`: a malformed page must not fail the
  refresh.
- `Scraper.close`: a half-open handle must not fail shutdown.

## Consequences

- Raising SEC's ceilings, or giving `www.sec.gov` and `data.sec.gov` the full
  10 req/s each, breaks SEC's fair-access policy: the limit is shared.
- Turning `http2=True` back on brings back "deque mutated during iteration"
  mid-sweep.
- Counting 404s (or any non-2xx final answer) as probe successes lets
  `symbols.resolve` drive every host to its ceiling.
- Removing the post-sleep circuit check in `_acquire` lets a queue of waiters
  pile onto a host that has just started refusing.
- Applying the caller's headers after the validators lets a stale validator
  overwrite a fresh one.
- Caching the `_INTRADAY` intervals serves stale bars as live.
- Changing `wires.py` `_TTL` away from the fast-lane cadence makes the lane
  either refetch mid-sweep or serve the previous tick.
- In `build_catalogue.py`, pinning only the ceiling, or pinning after the first
  request, leaves Yahoo starting at 4/s.
- Removing a containment `try` turns one bad symbol, page, chunk or LLM outage
  into a failed refresh.
