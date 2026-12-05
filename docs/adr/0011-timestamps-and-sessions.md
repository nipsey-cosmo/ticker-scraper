# ADR-0011: Timestamps, time zones and market sessions

- Status: accepted
- Date: 2026-12-05
- Code: `backend/normalize.py` (`parse_datetime`, `_from_epoch`, `_SESSIONS_UTC`, `markets_open`), `backend/services/dedup.py` (`_normalise`), `backend/services/prices.py` (`_store`, `in_session`, `in_hours`, `refresh_watchlist`), `frontend/src/pages/Graphs.tsx` (`readableDate`), `frontend/src/types/stock.ts` (`publish_time`), `backend/tests/test_normalize.py` (`TestParseDatetime`, `TestMarketHours`), `backend/tests/test_prices.py` (`SESSION_OPEN`, `TestSessionFilter`)

## Context

Sources hand us times in every shape: ISO 8601 with or without `Z`, RFC 822
(`Wed, 28 Jan 2026 22:07:57 +0000`), epoch seconds, epoch milliseconds, or
nothing at all. Exchanges report bars at their own session times, and the
markets we follow span Asia-Pacific, London and New York, so "is a market
open" is not one window. Times that are stored or compared inconsistently
sort wrong: RFC 822 strings sorted as text are meaningless (`'Feb' < 'Jan'`
alphabetically, `test_rfc822_string_would_not_have_sorted`).

## Decision

### One canonical form: ISO 8601 UTC

Everything is stored and served as ISO 8601 UTC, always (`publish_time` in
`frontend/src/types/stock.ts`). Because the form is canonical and fixed
width, string order is time order, and code relies on that:

- `prices.refresh_watchlist` compares `price_updated_at` as strings. A stock
  never quoted has none and compares as `""`, i.e. stale.
- `prices.in_session` takes `"HH:MM:SS"` out of an ISO stamp (`[11:19]`).
  Fixed width, so string order is clock order and no parsing is needed.

### Parsing (`backend/normalize.py` `parse_datetime`, `_from_epoch`)

- ISO is tried first: cheapest and by far the most common. Then RFC 822.
  Naive values are assumed UTC.
- Epoch values: `1e11` seconds is year 5138, so anything larger is
  milliseconds.
- No date at all (`backend/services/dedup.py` `_normalise`): we can't place
  the item in the feed, so it is treated as now rather than discarded, since
  scraped pages sometimes omit it.

Source-specific zones are handled at the parser (e.g. Finviz is US market
time with no marker; see ADR-0008).

### Daily bars are UTC days (`prices._store`)

Daily bars are stamped at midnight UTC so one trading day is one row
regardless of which session time the exchange reports. Dates from the API are
therefore already UTC days, and the frontend formats them as such:
`Graphs.tsx` `readableDate` turns `"2026-08-02"` into `"2 Aug 2026"` by
splitting the string, not by passing it through `Date` and the browser's
time zone.

### Market sessions (`normalize._SESSIONS_UTC`, `markets_open`)

Trading sessions are `(start, end)` minutes from UTC midnight: Asia-Pacific
(00:00-08:00), Europe/London (07:00-16:30) and the US (13:30-21:00). They are
listed separately rather than as the one range they currently span, so
narrowing the app to a single region later is an edit to this tuple and
nothing else. Weekends are closed (`test_weekends_are_closed`: 2026-08-01 is a
Saturday, 2026-08-02 a Sunday). There is no exchange holiday calendar: a
holiday costs one wasted refresh cycle, never a wrong price.

### Intraday session filter (`prices.in_session`, `in_hours`)

Bars are matched against the exchange's session as a **time of day**, not an
absolute window. Yahoo's `currentTradingPeriod` is the current *or next*
session: asked before the opening bell it names today's session while
`range=1d` hands back yesterday's bars, and matching absolute timestamps
drops a whole day of them (`test_yesterdays_bars_survive_todays_session_window`:
bars from the 26th, a session block naming the 27th). Pre-market bars that
slip past `includePrePost=false` are dropped
(`test_a_bar_outside_the_session_is_not_stored`: 13:20Z is pre-market; the
fixture session is 2026-08-27, a Thursday, 13:30-20:00 UTC, the New York
regular session).

The window can wrap: Sydney and Tokyo open before midnight UTC and close after
it, so when `start > end`, `in_hours` accepts `clock >= start or clock <= end`
rather than treating the window as empty.

## Consequences

- Storing any non-ISO or non-UTC time breaks every string comparison above
  silently: ordering, staleness and the session filter.
- Dropping the wrap branch in `in_hours` stores no intraday bars at all for
  Asia-Pacific listings.
- Matching intraday bars against absolute session timestamps instead of clock
  time drops a whole day of bars whenever the fetch runs before the open.
- Parsing API dates with `new Date()` in the frontend can show the previous
  day for anyone west of UTC.
- Collapsing `_SESSIONS_UTC` to one range makes restricting regions a rewrite
  instead of a tuple edit.
- Discarding undated items loses real stories from pages that omit the date.
