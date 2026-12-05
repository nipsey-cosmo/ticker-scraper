# ADR-0016: Event detection and move attribution

- Status: accepted
- Date: 2026-12-05
- Code: `backend/services/events.py` (`IMPACTS`, `UNCLAIMED_IMPACT`, `_PRIOR_LIMIT`, `_BATCH_SIZE`, `_judge`, `_build_prompt`, `_parse`, `_clean`, `_MOVE_BARS`, `_MOVE_SETTLE_HOURS`, `_MOVE_MAX_AGE_DAYS`, `attribute_pending`), `backend/services/calendar.py` (`_DAYS_AHEAD`, `_WHEN`, `refresh_watchlist`), tests in `backend/tests/test_events.py`, `backend/tests/test_prices.py` (`TestMoveAttribution`), `backend/tests/test_api.py` (`EARNINGS_DAY`)

## Context

An LLM reads each refresh's new articles, groups them into events and grades
each event's impact. It only has headlines and leads, not fundamentals.
Article timestamps are unreliable, which makes "what did the price do when this
news broke" hard to answer with a point-in-time delta. LLM calls are slow: a
60-article call took about 57 seconds (see ADR-0018 for the client side).

## Decision

### Impact is a coarse tier (`IMPACTS`, `UNCLAIMED_IMPACT`)

- Impact is one of `high`, `medium`, `low`, on purpose. A confidence score or a
  "≈4% of quarterly revenue" materiality estimate would be fake precision: we
  have headlines, not fundamentals.
- An article no event claimed is, by definition, nothing materially new, so it
  gets `low` (`UNCLAIMED_IMPACT`). In `_judge`, every article the model was
  shown comes out with a tier: the one its event carried, or `low`.
- The market reaction *is* computed, but as a window rather than a delta (see
  move attribution below); that distinction is the whole answer to the
  unreliable-timestamp problem.

### Batching the judge (`_BATCH_SIZE`, `_judge`)

- `_BATCH_SIZE` (40) is how many articles go into one call. It is not a cap on
  the refresh: a larger batch is *paged*, so every inserted article is judged
  and comes out with a tier.
- Bounding the prompt matters because both the reasoning spend and the
  wall-clock scale with it: a 60-article call already took ~57 seconds.
- It was dropped from 60 when article bodies joined the prompt (2.3): a body
  costs roughly twice a description, so the page shrank to keep the prompt, and
  the ~57s wall-clock, where they were.
- Each page is judged independently, so one slow or malformed page costs its own
  articles a tier and no others
  (`TestCallBudget.test_one_failed_page_does_not_cost_the_others_their_tier`:
  page one timed out and stays unjudged; page two still got its tier).
- The call's cost is charged once, against the first event: the call covered
  them all, and splitting it would imply a per-event cost that was not paid.

### The prompt (`_build_prompt`, `_PRIOR_LIMIT`)

- The upcoming earnings date is included: it is the one thing the model cannot
  infer from headlines. Without it, "reports in three days" has to be guessed
  from coverage.
- Each article contributes its extracted body where there is one and the feed's
  teaser otherwise, truncated hard either way: this is the lead, not the
  article.
- Prior coverage is capped at `_PRIOR_LIMIT` (60), the same cap
  `summarise_stock` uses.
- Article numbers in the reply are 1-based indexes into the batch, in the order
  passed in.

### Parsing the reply (`_parse`, `_clean`)

- One malformed event does not discard the rest: the useful ones are still
  useful, and dropping the batch would lose a genuine high-impact event to a
  typo in an adjacent one.
- Out-of-range article numbers are dropped rather than clamped: a hallucinated
  index must not silently attach an event to an unrelated article.

### Move attribution (`_MOVE_BARS`, `_MOVE_SETTLE_HOURS`, `_MOVE_MAX_AGE_DAYS`, `attribute_pending`)

- `_MOVE_BARS` (24): two hours of trading, counted in 5m bars so an overnight
  gap is not mistaken for a flat reaction. Long enough for a real reaction to
  play out, short enough that the next piece of news is usually not the thing
  being measured.
- The window runs from the bar the news landed in: a story at 14:02Z lands
  inside the 14:00 bar, which is the base, the last price before anyone could
  have read the story. 24 bars on from 14:00 is 16:00.
- Counted in bars, not clock time: for news after the first day's last bar, a
  two-hour clock window would find nothing and report 0%, while a 24-bar window
  crosses into the next day.
- `_MOVE_SETTLE_HOURS` (72): how long after an event before its window is
  treated as closed. Comfortably more than two hours, because those are trading
  hours: an event at Friday's close does not finish its window until Monday
  morning.
- `_MOVE_MAX_AGE_DAYS` (14): intraday bars are pruned at a fortnight
  (`jobs.prune`), so an older event can never be attributed. Matching the two is
  what lets a failed attribution simply age out instead of needing a "we tried"
  column.
- `attribute_pending` skips an event whose backing articles are gone (nothing
  to anchor to) or that has no intraday cover for its window. An event is
  measured once; a second pass must not re-examine it.

### Earnings calendar (`backend/services/calendar.py`)

- `_DAYS_AHEAD` (14): far enough ahead to be useful, short enough to stay one
  small daily sweep.
- `_WHEN` normalises Nasdaq's `time` marker to the two states that change how a
  date reads (pre: before the open; post: after the close).
- `refresh_watchlist`: first hit wins. The days are scanned in order, so that is
  the next earnings date rather than an arbitrary one.
- A day with no earnings answers 200 with a null `rows`, which is not a failure
  (`EARNINGS_DAY` fixture in `backend/tests/test_api.py`, trimmed from a live
  pull).

### Tests

`_HEADLINES` in `backend/tests/test_events.py` are distinct stories, not
variations: near-identical titles would be collapsed by clustering (ADR-0010)
before they ever reached the event layer.

## Consequences

- Raising `_BATCH_SIZE` back toward 60 with bodies in the prompt pushes calls
  past the wall-clock the client tolerates; whole pages then come back
  unjudged. Turning it into a cap on the refresh leaves articles without a tier.
- Clamping out-of-range indexes in `_clean` attaches events to unrelated
  articles.
- Measuring the window in clock time reports 0% for after-hours news.
- Shortening `_MOVE_SETTLE_HOURS` measures windows that have not closed (a
  Friday-close event over the weekend).
- `_MOVE_MAX_AGE_DAYS` must track the intraday prune age in `jobs.prune`; if the
  prune gets shorter, events become unattributable before they age out.
- Replacing tiers with a numeric score claims precision the inputs do not have.
