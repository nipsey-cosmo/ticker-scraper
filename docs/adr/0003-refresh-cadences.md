# ADR-0003: Refresh cadences and per-refresh fetch limits

- Status: accepted
- Date: 2026-12-05
- Code: `backend/settings.py` (`*_REFRESH_MINUTES`, `NEWS_FAST_MINUTES`, `BODY_FETCH_LIMIT`), `backend/scheduler.py` (job table, `main`), `backend/jobs.py` (`_last_price_refresh`, `_backfilling`, `refresh_all`, `prune`, `INTRADAY_RETENTION_DAYS`), `backend/main.py` (`lifespan`), `backend/tests/test_prices.py` (`TestPriceCadence`), `backend/tests/test_stream.py` (`TestPollGate`)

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

### The scheduler job table (`backend/scheduler.py`)

- **`refresh_quotes`**, every minute. The job returns at once whenever every
  market is shut, so it buys a one-minute price in session without scraping
  all night. Beneath the live price stream (ADR-0013) it is the gap-filler:
  the stocks the stream does not feed, and all of them while the socket is
  down.
- **`refresh_prices`**, the chart chain on a five-minute tick: the full pass
  (daily bars, splits, dividends) once an hour, and in between, during a
  session, only the quotes that neither the stream nor the spark job kept
  fresh. Shut, the in-between ticks do nothing.
- **`refresh_intraday`** stays on the five-minute tick and skips itself
  outside session hours. Spark's 5m series is close-only, with no volume or
  OHLC, so it cannot stand in for these bars. Move attribution rides along
  with this job.
- **`refresh_news_fast`**, the fast lane. Cheap because the HTTP/1.1
  conditional GET (ADR-0007) turns an unchanged feed into a 304 with no body.
- **`refresh_earnings`**, cron at 09:00 UTC: before the US pre-market window,
  so a date announced overnight is on the stock before anyone looks at it.
- **`refresh_social`** rides the news lane's cadence
  (`NEWS_REFRESH_MINUTES`): mention velocity moves over hours, and one call
  covers the whole watchlist.
- **No catalogue job.** Instruments arrive from Yahoo search when one is
  followed (see `routes/watchlist.py`), so there is nothing to bulk refresh.

### The hourly gate (`backend/jobs.py` `_last_price_refresh`)

A monotonic stamp of the last full chart pass drives the hourly cadence. It
starts at minus infinity, not `0.0`: the monotonic clock can start near zero,
so a machine up for less than an hour would otherwise skip the start-up pass
while markets are shut. `TestPriceCadence.test_closed_market_ticks_stay_hourly`
checks this five seconds after boot: the start-up pass must still run.
`TestPollGate` covers the stream interplay: quotes the stream has just flushed
(the test fixture quotes AAPL, as a stream flush would; 6RJ0 has none) skip the
fast poll, and the full sweep still runs hourly while streaming (the pass
re-stamps the hour).

### Manual refresh (`backend/jobs.py` `refresh_all`)

Not `refresh_prices()` while a market is open. Off the hour that tick only
walks stale quotes, and whoever pressed refresh wants the bars, splits and
dividends too. Shut, the hourly gate still applies: the price cannot move, so
a second press has nothing new to fetch.

### Start-up order (`backend/scheduler.py` `main`, `backend/main.py` `lifespan`)

The scheduler brings everything current on start rather than idling until the
first tick: catch-up, prices, intraday, news, sentiment, earnings, social.

The stream thread starts **after** the start-up price pass, so every followed
symbol has been charted and `yahoo.minor_units` knows its divisor: the stream
drops a tick it cannot scale rather than guess (ADR-0013, ADR-0014). It is a
daemon thread, so Ctrl+C is not held up by a socket waiting on its next tick.

The API's `lifespan` finishes any backfill interrupted by a restart, off the
request path so startup isn't blocked on network I/O.

### Backfill (`backend/jobs.py` `_backfilling`)

One backfill per symbol at a time. Adding a stock twice in quick succession
would otherwise fan out two identical month-long scrapes.

### Retention (`backend/jobs.py` `prune`, daily at 03:30 UTC)

- **5m intraday bars: `INTRADAY_RETENTION_DAYS` = 14.** A fortnight is long
  enough that every event reaches its attribution window with bars still on
  disk, short enough that the table stays small. At ~78 rows per stock per
  trading day they would be the largest table in the database inside a month,
  and nothing reads them once an event is past attributing.
- **Daily price points: 400 days.**
- **Source yields: 365 days.** `/health` only ever asks for the last week of
  yields; a year of daily rows per source is already generous for looking
  back at when a source died.

## Consequences

- Raising a cadence or a fetch limit multiplies outbound requests; check the
  rate limiter before doing it.
- The daily rollup (`aggregate_sentiment`, 22:00 UTC) runs after the US close
  (20:00 UTC in summer, 21:00 in winter).
- Initialising `_last_price_refresh` to `0.0` looks equivalent and is not: on a
  freshly booted machine with markets shut, the start-up chart pass is
  skipped.
- Moving `refresh_intraday` onto spark to save requests loses volume and OHLC;
  spark's 5m series cannot replace it.
- Starting the stream thread before the start-up price pass means ticks for
  minor-unit symbols arrive before their divisor is known, and are dropped.
  Making it non-daemon makes Ctrl+C hang on the socket.
- Pointing `refresh_all` at `refresh_prices()` makes an in-session manual
  refresh fetch only stale quotes, not bars, splits or dividends.
