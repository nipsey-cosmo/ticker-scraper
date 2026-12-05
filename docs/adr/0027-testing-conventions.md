# ADR-0027: Testing conventions

- Status: accepted
- Date: 2026-12-05
- Code: `backend/tests/conftest.py` (`_point_at_the_test_database`, `temp_db`, `client`),
  `backend/tests/test_api.py` (`days_ago_iso` import, `TestStockDetail.test_price_history_shape`, `TestTrendingNews.seed`),
  `backend/tests/test_prices.py` (`TestHistoryBackfill._nothing_asked_yet`, `TestPriceCadence._clock`),
  `frontend/src/lib/router.test.ts` (`afterEach`),
  `frontend/src/components/graphs/StockCharts.test.tsx` (`vi.mock('@/lib/plotly')`)

## Context

Tests run against a real database and the real app lifespan, and several
pieces of state live in module globals that a database reset does not touch.
Routes filter by `?days=` windows relative to today. jsdom keeps one history
per test file and cannot draw Plotly charts.

## Decision

### Isolate the database and module-global state (`conftest.py`, `test_prices.py`)

- `_point_at_the_test_database`: the shipped seed file must never reach the
  test database. `client` starts the real lifespan, and ten thousand
  instruments would break every count.
- `temp_db` resets the LLM rejected-key latch. Truncating `app_config` resets
  the flags, but the latch lives in a module global; without the reset a test
  that trips it silently disables the LLM for every test that runs after it.
- `TestHistoryBackfill._nothing_asked_yet` resets the once-a-day backfill memo,
  which is a module global; without it one test's ask would silence the next
  test's.
- `TestPriceCadence._clock` is left at its module default, so the start-up case
  tests the real initial value; `setattr` only makes sure the test's stamps are
  undone.
- `router.test.ts` restores the path in `afterEach`: jsdom keeps one history
  per file.

### Stub the network, not the query (`conftest.py` `client`)

Only the network call is stubbed. `prices.get_series` still reads the DB, so
route tests exercise the real query.

### Fixture dates are relative to today (`test_api.py`)

Fixture dates use `normalize.days_ago_iso`, not fixed dates. A hardcoded date
eventually ages past the `?days=` window and the test starts failing on a
calendar boundary rather than on a code change
(`TestStockDetail.test_price_history_shape`).

### Fixtures say what they rely on (`test_api.py` `TestTrendingNews.seed`)

Seeds note the state they depend on from shared fixtures: AAPL is already
priced at -0.556% by the `stocked_db` fixture; 6RJ0 is followed but has no
quote, so it has no move to rank by.

### Mock Plotly in jsdom (`StockCharts.test.tsx`)

`@/lib/plotly` is mocked. Plotly draws to a real canvas/SVG and does nothing
useful in jsdom. What matters is that the trace builders run without throwing
and that the empty branches short-circuit before reaching them (see ADR-0024).

## Consequences

- Letting the seed file load in tests breaks every count.
- Removing the latch reset in `temp_db`, or the memo reset in
  `_nothing_asked_yet`, makes tests order-dependent: one test silently changes
  the outcome of the ones after it.
- Stubbing `prices.get_series` instead of the network call stops route tests
  exercising the real query.
- Replacing relative fixture dates with fixed ones produces tests that pass
  today and fail on a future date with no code change.
- Not restoring the jsdom path leaks routing state between tests in a file.
