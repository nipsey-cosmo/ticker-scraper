# ADR-0003: Refresh cadences and per-refresh fetch limits

- Status: accepted
- Date: 2026-12-05
- Code: `backend/settings.py` (`*_REFRESH_MINUTES`, `NEWS_FAST_MINUTES`, `BODY_FETCH_LIMIT`)

## Context

Every poll is load on someone else's servers. A closed market's price cannot
move, so polling it buys an unchanged number.

## Decision

Three price cadences, and only the hourly one keeps running once every major
market is shut:

| Setting | Default | What runs |
|---|---|---|
| `QUOTE_REFRESH_MINUTES` | 1 | Batch quotes from Yahoo spark, only while a market is open |
| `PRICE_REFRESH_OPEN_MINUTES` | 5 | The chart chain, only for quotes spark left stale (older than two quote intervals) |
| `PRICE_REFRESH_MINUTES` | 60 | The full chart pass: daily bars, splits and dividends, open or shut |

News has an hourly lane and a fast lane (`NEWS_FAST_MINUTES`, 2). The fast
lane carries only sources where minutes matter: a filing is public the moment
it is accepted, and the write-ups follow it.

Article body extraction costs one request per article, the same as an image,
and is capped the same way. `BODY_FETCH_LIMIT` is small on purpose: extraction
runs before scoring, so the limit is what keeps one refresh from turning into
hundreds of fetches.

## Consequences

- Raising a cadence or a fetch limit multiplies outbound requests; check the
  rate limiter before doing it.
- The daily rollup (`aggregate_sentiment`, 22:00 UTC) runs after the US close
  (20:00 UTC in summer, 21:00 in winter).
