# ADR-0013: Live price stream

- Status: accepted
- Date: 2026-12-05
- Code: `backend/services/stream.py` (`_REGULAR`, `MAX_TICK_AGE_SECONDS`, `RESUBSCRIBE_SECONDS`, `FLUSH_SECONDS`, `run`, `_session`, `_resubscribe`), `backend/services/yahoo.py` (`minor_units`, `spark`, `parse_pricing`, `_ID`/`_PRICE`/`_TIME`/`_MARKET_HOURS`/`_CHANGE_PERCENT`/`_CHANGE`), `backend/scheduler.py` (`main`), `backend/tests/test_stream.py` (`AAPL_POST_MARKET`, `BTC_LIVE`, `FTSE_REPLAYED`, `encode`, `TestDecode`, `TestSession`)

## Context

Yahoo's WebSocket price stream (`wss://streamer.finance.yahoo.com/?version=2`)
delivers a tick roughly every second per symbol during a session, where the
poll makes one chart request per stock every five minutes. It needs no key,
cookie or crumb, just an `Origin` of finance.yahoo.com and a browser
User-Agent. Replies are JSON whose `message` is one base64 protobuf tick. It is
undocumented, and it misbehaves in specific ways:

- It replays the last tick of a shut market now and then, still flagged as the
  regular session: `^FTSE` four hours after the London close, `^N225` three
  days after Tokyo's. The `FTSE_REPLAYED` fixture was received 2026-11-23
  20:38:59 UTC, four hours after the London close, still flagged regular; its
  own timestamp says 16:35:30.
- Delayed exchanges are live at a distance: Tokyo ticks arrive a steady 15
  minutes old (the same delayed price the chart serves), and US ticks ran up
  to 47 s behind at the closing bell.
- It carries no currency for equities.

The stream sits above the poll, not instead of it (ADR-0003, ADR-0012): it
writes only the quote row, and the poll skips any stock whose quote is fresh.
The only thing that hands a quiet stock back to the poll is that its quote
ages.

## Decision

### Only real, current, regular-session ticks are stored (`_session`)

- **Regular session only** (`_REGULAR` = 1, the tick's `marketHours`), as
  `prices._nasdaq_session` does for the poll: an extended-hours print is not
  the day's price. 2 is post-market; pre-market is 0, so it never arrives
  (proto3 omits a zero), which is why only an explicit 1 counts.
- **Age by the tick's own clock, not the moment it arrived**
  (`MAX_TICK_AGE_SECONDS` = 30 minutes). A tick older than this by its own
  timestamp is a replay, not a quote. The write stamps the row as updated now,
  and that stamp is all that hands a quiet stock back to the poll, so a
  replayed price must never earn it. A tick with no time at all reads as 1970
  and is dropped too. Half an hour, because Tokyo's steady 15-minute delay and
  the US's 47 s closing-bell lag are live
  (`test_only_a_tick_that_is_itself_recent_is_stored`, with Tokyo at 15 min
  2 s as a stored case).
- **Never guess a currency divisor.** The stream carries no currency, so
  `yahoo.minor_units` (Yahoo symbol -> minor-unit divisor, as last seen on a
  chart call) is the only place it can learn that SHEL.L is quoted in pence.
  No divisor means the symbol has not been charted since start-up; a wrong
  guess is a 100x error on a stored price, so the tick is dropped. This is why
  the scheduler starts the stream after the start-up price pass (ADR-0003).
  `yahoo.spark` also writes `minor_units`, same as `chart()`: the stream learns
  a new follow's divisor from whichever call names the symbol first, and spark
  names it within a minute where the chart pass can take an hour.
  `minor_units` is written by the job threads and read by the stream thread;
  single key assignments, which the GIL keeps whole.
- **Minor-unit lines stay on the poll for now.** The guard is
  `minor_units.get(symbol) != 1.0`, so lines with divisor 100 are subscribed
  but not stored (`test_minor_unit_symbols_are_left_to_the_poll`: SHEL.L is
  followed, just not stored). Whether the stream quotes them in pence or pounds
  was never verified: London was shut at every probe. Open issue: probe SHEL.L
  after 08:00 UTC and compare against chart `regularMarketPrice`, then divide
  stream prices by the divisor in `_session` and lift the `!= 1.0` guard
  (keep skipping symbols with no known divisor). See ADR-0014.
- **Currency `None`.** None keeps the stored currency: `bulk_set_quotes`
  COALESCEs it (the test asserts `quote_currency` stays `"USD"`).

### Coalesced writes (`FLUSH_SECONDS`)

Ticks are coalesced: the last one per symbol wins, and the lot is written in
one `bulk_set_quotes` every `FLUSH_SECONDS` (5). Many ticks in one window are
one write of the last price, and the quiet window after it writes nothing:
re-flushing an old tick would keep re-stamping it fresh and stop a silent
stream ever handing the stock back to the poll. A failed flush does not kill
the loop; the failed window's quote is kept and lands with the next one.

### Subscriptions (`_resubscribe`, `RESUBSCRIBE_SECONDS`)

Every `RESUBSCRIBE_SECONDS` (15) the full followed list is re-sent. This is
also how a follow made in the API process reaches the scheduler process: the
watchlist is re-read from the database on the same beat
(`test_a_new_follow_is_subscribed_next_cycle`, 5 s, 10 s, 15 s). The 15 s
re-subscribe is also the assumed keep-alive (a socket stayed up 70 s without
one).

Several short names can share one listing (6RJ0 and RKLB are both Rocket Lab),
and a tick for RKLB must update every one of them
(`test_tick_lands_on_the_short_name_not_the_yahoo_symbol`).

### Decoding (`yahoo.parse_pricing`)

Only the stream field numbers that are read (`_ID`=1, `_PRICE`=2, `_TIME`=3,
`_MARKET_HOURS`=7, `_CHANGE_PERCENT`=8, `_CHANGE`=12) are named; every other
field is skipped by its wire type, so a field Yahoo adds tomorrow costs
nothing. `groups` is not in this schema. Time is sint64 zigzag: a non-negative
n travels as 2n (`encode` in the tests).

A truncated payload returns None (`TestDecode.test_truncated_payload_returns_none`):
the capture lost its base64 padding too, which alone is fatal, and with the
padding put back the cut protobuf underneath must still be refused, because
the last field has a tag and no value.

Fixtures are real captures: `AAPL_POST_MARKET` (a post-market AAPL tick) and
a BTC tick cut off at field 47's tag, both from the live stream; `BTC_LIVE`
holds complete ticks captured 2026-11-23 ~20:18 UTC, US regular session open.

## Consequences

- Judging tick age by arrival time, or dropping the age check, lets replayed
  `^FTSE`/`^N225` ticks stamp old prices as fresh and keeps the poll away from
  those stocks indefinitely.
- Tightening `MAX_TICK_AGE_SECONDS` well below 15 minutes drops every Tokyo
  tick.
- Accepting `marketHours` values other than 1 stores extended-hours prints as
  the day's price.
- Guessing a divisor when `minor_units` has none, or starting the stream before
  the start-up chart pass, risks a 100x stored price. Lifting the `!= 1.0`
  guard before the pence/pounds question is verified risks the same.
- Writing a currency from the stream overwrites the stored one with nothing.
- Re-flushing the last tick every window stops a silent stream ever handing a
  stock back to the poll.
- Keying ticks by Yahoo symbol instead of fanning out to short names leaves
  the second short name for a shared listing frozen.
