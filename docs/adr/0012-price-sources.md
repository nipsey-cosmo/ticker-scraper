# ADR-0012: Price sources, history and splits

- Status: accepted
- Date: 2026-12-05
- Code: `backend/services/prices.py` (`refresh_stock`, `refresh_one`, `_store`, `_store_corporate_actions`, `_cnbc_history`, `_CNBC_SUFFIX`, `_HISTORY_DAYS`, `_HISTORY_GRACE_DAYS`, `_history_asked`, `_INTRADAY_RANGE`), `backend/services/yahoo.py` (`_CHART_HOSTS`, `parse_chart`, `_SPARK_CHUNK`), `backend/db/prices.py` (`upsert_points`), `backend/routes/stocks.py` (`price_history`), `backend/tests/test_prices.py` (`CNBC_BARS`, `CNBC_UNKNOWN`, `NASDAQ_AFTER_HOURS`, `TestCnbcHistory`, `TestHistoryBackfill`, `TestSparkQuotes`)

## Context

Prices come free of charge from undocumented endpoints run by three
operators: Yahoo (stream, spark, chart v8), Nasdaq and CNBC. Any of them can
throttle, change shape or vanish. Only Yahoo's chart returns daily bars with
the quote, so a Yahoo outage used to leave the quote fine and the chart
quietly frozen. Splits arrive on the same Yahoo response and must rescale
history already on disk. Each source has payload quirks that, if read
naively, store wrong numbers. (Cadences are in ADR-0003, the live stream in
ADR-0013, minor-unit currencies in ADR-0014.)

## Decision

### The chain

Quotes come, freshest first, from the Yahoo stream and Yahoo spark, and
beneath both the per-stock chain: Yahoo chart v8 (quote and daily history in
one request), then Nasdaq quote (US listings), then the CNBC quote API.
Diversifying across suppliers is what keeps this polite: a throttled Yahoo
drops its rate and the next source picks up the slack.

- **Two Yahoo chart hosts** (`yahoo._CHART_HOSTS`): `query1` and `query2`
  serve identical data. When one starts throttling, the other is usually still
  happy: a free extra rate budget.
- **Spark batches of 20** (`yahoo._SPARK_CHUNK`). Spark answers twenty symbols
  per request; a twenty-first fails the whole request with a 400 rather than
  truncating. A symbol shared by several followed short names quotes every one
  of them, and stocks that are followed but never resolved (or not in the
  catalogue) are left out (`TestSparkQuotes`).
- **Nasdaq blocks swap meaning with the session** (`NASDAQ_AFTER_HOURS`, a real
  Nasdaq shape): once the bell goes, `primaryData` becomes the extended-hours
  print and `secondaryData` holds the regular close.
- **CNBC symbols** (`_CNBC_SUFFIX`): Yahoo exchange suffix -> CNBC country code
  (`L` -> `GB`, `PA` -> `FR`, `T` -> `JP`, ...), for the cases where CNBC will
  not take the Yahoo symbol as-is. An unknown CNBC symbol is an HTTP 200 with
  no `barData` at all (`CNBC_UNKNOWN`).

### Reading Yahoo's chart payload (`yahoo.parse_chart`)

- A bar with no close is a market holiday and is skipped entirely. The other
  four fields are independent: Yahoo will happily hand back a real close with
  a null high, so each is read separately and stored as nullable rather than
  defaulted to zero, which would render as a real trade.
- Previous close: `previousClose` is the reliable field; `chartPreviousClose`
  is the close before the window; the prior bar is the last resort.

### Never blank stored OHLC (`db/prices.py` `upsert_points`)

The upsert uses `COALESCE` on update for open, high, low and volume, so a later
close-only write (a snapshot landing on the same slot as a bar) cannot blank an
OHLC we already have.

### History fallback from CNBC (`_history_backfill`, `_cnbc_history`)

When a quote arrives without bars (Nasdaq and CNBC quotes carry none), CNBC's
daily-bar endpoint fills the gap.

- **`_HISTORY_DAYS` = 31**, always the same window whatever range the refresh
  asked Yahoo for: the fallback only runs once the stored series is days
  behind, and a month covers any gap the grace window lets open plus the
  chart's own span.
- **`_HISTORY_GRACE_DAYS` = 4.** A daily bar can legitimately be this old and
  still be current: Friday's close is the newest thing that exists until
  Monday, and a public holiday stretches that further.
- **Once per UTC day per stock** (`_history_asked`: short name -> the UTC date
  the fallback was last asked). In memory only: a restart costing one extra
  request per stale stock is not worth a table.
- **Whole-day stamps** in the request (`YYYYMMDD000000` to `YYYYMMDD235959`),
  so every refresh on the same day asks for the same URL and the scraper's
  cache can answer a repeat. The bars are requested unadjusted
  (`TestCnbcHistory.test_translated_symbol_is_used_when_the_yahoo_form_fails`).
- **CNBC bar shape** (`CNBC_BARS`, a live SHEL.L answer trimmed to three bars):
  prices are strings in the quote's units (pence here), oldest first, and the
  response names no currency, so units come from CNBC's quote for the same
  symbol.
- **No fallback for Sydney and Auckland** (`.AX`, `.NZ`). Yahoo stamps their
  daily bars one UTC day early, so CNBC's local-date bars would land a day off
  Yahoo's rows and duplicate or drop a session at the seam. Upgrade path: fix
  Yahoo's stamping for them, then delete this skip.

### Splits: adjust before storing (`_store`, `refresh_stock`, `_store_corporate_actions`)

Yahoo returns the requested window *already* split-adjusted, so incoming bars
are on the new scale while rows stored before the split are still on the old
one. `_store` records corporate actions **before** the points, and that
ordering is the whole trick: adjusting first moves only the stale rows; the
fresh ones then land on top at the scale they arrived in. Insert first and the
adjustment would divide the new bars through a second time.
(`TestHistoryBackfill.UNADJUSTED`: a 4:1 split on 2026-07-26; unadjusted, the
bar before it is on the old scale and the bar after on the new one.)

`refresh_stock` also records corporate actions **first** when the quote has no
points, before `_history_backfill`, because the backfill rescales by the
splits *on record*. Yahoo can answer with a price and a split but no bars (a
halted line); left to `_store`, that split would be recorded after the
old-scale bars were built and its one rescale would run before they were
written. `_store` repeating this is a no-op: `record_split` is the guard, and
a split already recorded is already applied.

### Other ordering details

- `refresh_one` classifies a stock after its quote, so a classification lookup
  can never cost the price its refresh. It only ever does work once per stock.
- `routes/stocks.py` `price_history` re-reads the stock row after
  `get_series`, because `get_series` may have refreshed it.
- `_INTRADAY_RANGE` = `"1d"`. One trading day of 5m bars is ~78 rows. A day's
  range is all that is needed: the fortnight of history builds up a day at a
  time from repeated calls, and asking for more would re-download bars already
  stored on every tick.

## Consequences

- Inserting points before recording a split double-adjusts the new bars.
  Moving the early `_store_corporate_actions` call out of `refresh_stock`
  leaves halted lines' backfilled history on the old scale.
- Dropping `COALESCE` from `upsert_points` lets a snapshot wipe a bar's OHLC.
- Defaulting null high/low/open/volume to zero draws fake trades on the chart.
- Raising `_SPARK_CHUNK` above 20 makes every spark request fail with a 400.
- Removing the once-per-day gate or the grace window turns a Yahoo outage into
  a month of bars per stock every five minutes.
- Removing the `.AX`/`.NZ` skip duplicates or drops a session at the seam
  between CNBC and Yahoo rows.
- Using precise timestamps in the CNBC bars URL defeats the cache.
- Not re-reading the row in `price_history` serves the pre-refresh quote next
  to the refreshed series.
- The CNBC endpoints are unofficial; `test_cnbc_history` in the live suite is
  the alarm if they vanish.
