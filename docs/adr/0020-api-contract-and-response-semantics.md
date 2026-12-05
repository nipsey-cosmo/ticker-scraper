# ADR-0020: API contract and response semantics

- Status: accepted
- Date: 2026-12-05
- Code: `backend/routes/schemas.py` (`Stock`, `Sector`, `NewsArticle`, `BarSeries`, `StockGraph`, `UniverseStock`, `AppConfig`, `to_stock`), `backend/routes/news.py` (`events_router`, `feed`, `trending`, `story`), `backend/routes/graphs.py` (`_z_scores`, `_bucketed_sentiment`, `stock_graph`, `universe_graph`), `backend/routes/insights.py` (`build`), `backend/tests/test_api.py` (`APEWISDOM`), `frontend/src/services/api.ts` (`ApiError`, `errorMessage`), `frontend/src/services/newsApi.ts` (`SortKey`), `frontend/src/types/stock.ts`, `frontend/src/types/graphs.ts`, `frontend/src/hooks/useMoves.ts`, `frontend/src/hooks/useSentiments.ts`, `frontend/src/hooks/useWatchlist.ts` (`addStock`), `frontend/src/components/graphs/StockCharts.tsx`

## Context

The backend and the frontend share one contract: the Pydantic models in
`routes/schemas.py`, mirrored by hand in the TypeScript types. Many fields are
legitimately absent: a stock with no scored coverage, an article the event
layer never judged, a non-US listing with no earnings date, a bucket with no
articles. If absence is collapsed into a default value (0, 'low', an empty
list), the UI shows a real-looking reading that is false. The graphs also do
real arithmetic (rolling averages, drawdown, returns, z-scores), and that has
to live somewhere it can be tested.

## Decision

### The frontend types mirror the backend schemas

- `frontend/src/types/stock.ts` mirrors `routes/schemas.py` on the backend.
- `frontend/src/types/graphs.ts` mirrors `StockGraph` / `UniverseGraph` in
  `routes/schemas.py`.
- `SortKey` in `frontend/src/services/newsApi.ts` mirrors `_SORTS` in
  `db/news.py`. `'coverage'` is "most news articles".

### Null means "no data", never a neutral value

Throughout the contract, null/None is a distinct answer, not a missing default:

- **Sentiment** (`types/stock.ts` `sentiment`): −1 … 1, or null when not yet
  scored. In `types/graphs.ts`, `sentiment` is the article-weighted mean,
  −1..+1; null means no coverage, not neutral coverage.
- **Impact** (`NewsArticle`, `types/stock.ts` `impact`): `'high' | 'medium' |
  'low'` from the event layer. None means unjudged: the article predates the
  feature (stored before the event layer existed) or the LLM judge could not be
  reached for that batch. That is not the same as a judged `'low'`. The TS
  field is optional because the value is genuinely absent, not merely unknown.
- **Earnings date** (`Stock`): ISO date, and `'pre' | 'post'` for which side of
  the bell. Absent for a non-US listing, which is a null rather than a failure.
- **Shared story** (`NewsArticle`): shared by every stock this one story
  touches. None is the common case: most stories are about a single company.
- **Move percent** (`NewsArticle`, `types/stock.ts` `movePercent`): the stock's
  price move, only set on `/news/trending`, which ranks by it.
- **Divergence** (`UniverseStock`, `types/graphs.ts` `divergence`):
  z(sentiment change) − z(return), across the universe. None when the stock is
  missing either input.
- **Sector parent** (`Sector`): the coarse bucket an industry belongs to; None
  on group rows. "group" is Yahoo's coarse bucket (Industrials); "industry" is
  the precise one (Aerospace & Defense). Both are offered as filters.

The frontend honours the same rule when it joins data:

- `useMoves`: both sources are already fetched for the panels above the fold,
  so this is a join over the query cache rather than a request of its own. A
  symbol missing from the map has no quote yet; the chip then shows the ticker
  alone rather than inventing a zero.
- `useSentiments`: a symbol absent from the map has no scored coverage in the
  window; the chip shows the ticker alone rather than implying a neutral 0.00,
  which is a real reading and would be a lie here.

### Other field semantics

- **Reddit mentions** (`Stock`): mentions now, and the 24h change. A separate
  signal from sentiment: loudness and tone are different axes. The test
  fixture `APEWISDOM` in `backend/tests/test_api.py` is trimmed from a live
  pull. Walmart is the shape that matters: 13 mentions to 155 in a day is the
  signal, and its absolute level says nothing on its own.
- **Currency** (`to_stock`): the quote currency is the one the price is
  actually in. The catalogue currency is unreliable (Trading212 lists TSLA as
  EUR).
- **AI flags** (`AppConfig`): `llmScraping` AND a usable key; `aiSummaries` AND a
  usable key.
- **Insights** (`routes/insights.py` `build`): a stock that just turned negative
  is news; one that is always negative is not.

### News routes: scope, ordering and bounds

- **`feed`** (`routes/news.py`): `None` for the symbol list means "every stock
  we hold" downstream, which is different from an empty list ("no stocks"), so
  the two cases cannot be collapsed. A free-text search is explicitly not
  watchlist-scoped: the user asked for matching articles, not matching articles
  about stocks they follow.
- **`trending`**: `per_stock` is bounded by `limit`, not below it. Filtered to
  one ticker the client asks for `per_stock == limit`, and a tighter cap here
  just 422s the section.
- **Route order** (`story`): declared above `/{news_id}` for the same reason
  `/trending` and `/latest` are: a literal segment declared after a path
  parameter never matches.
- **`events_router`**: its own router, not a `/news` subpath. An event is a
  judgement about a set of articles, not one of them, and `/news/{news_id}`
  would shadow `/news/events`.

### Errors

`frontend/src/services/api.ts` turns non-2xx responses into an `ApiError`:

- `errorMessage`: FastAPI puts the reason in `detail`; validation errors make
  it a list.
- `ApiError.isConflict`: the stock is already on the watchlist. `addStock` in
  `useWatchlist.ts` rejects with an `ApiError`, and `isConflict` means it was
  already there.
- `ApiError.isUnavailable`: a feature that needs an optional API key the
  backend doesn't have.

### Graph arithmetic is server-side, on a bucket grid

The backend owns all the arithmetic; nothing is recomputed in the client.
`StockCharts.tsx` reads arrays the API already aligned to a bucket grid, so
there is no arithmetic there beyond marker sizing. Anything that looked like a
calculation in the reference deck (rolling averages, drawdown, returns)
happens server-side, where it is under test.

- **Grid** (`types/graphs.ts` `Bucket`, `StockGraph`): `Bucket` is how wide one
  column of the grid is, chosen by the backend from the timeframe. Every array
  in `StockGraph` is index-aligned to `buckets`, nulls included, so a chart maps
  arrays onto axes without joining anything on a date.
- **Trailing averages** (`routes/graphs.py` module constants, `StockGraph`):
  trailing-average windows are in buckets. The example dashboard called these
  "3-week" and "6-week" because its grid happened to be weekly; here the grid
  changes with the timeframe, so they are 3 and 6 *buckets*, sent in buckets so
  the UI labels them from the bucket it was told about.
- **Drawdown** (`StockGraph`): percent below the running peak. **Sentiment**:
  article-weighted mean, −1..+1.
- **Period span** (`StockGraph`): the days `periodReturn` actually spans. This
  is routinely narrower than the timeframe requested, because price history
  only goes back as far as the backfill did. The UI labels the figure with
  these, not with `days`.
- **Data end** (`StockGraph`): the most recent day holding a price or an
  article. The grid always runs to today; this says where the data stops.
- **Weighted sentiment** (`_bucketed_sentiment`): avg × n recovers the bucket's
  score total, which is what a weighted mean needs; the row itself only
  carries the daily average.
- **Candles** (`stock_graph`, `BarSeries`): the candles get their own, coarser
  grid, and their own coverage counts, because the lower panel has to add up
  to the candle above it. The lower panel is coverage, not volume.
- **Correlation** (`stock_graph`): pairs bucket-over-bucket price change with
  that bucket's sentiment, and only where both exist. A bucket with no coverage
  is not a bucket with neutral coverage.
- **Universe** (`universe_graph`): only the closes matter; the universe charts
  rank stocks by what the period did to them, and no view on this side draws a
  bar. Divergence is only meaningful relative to the rest of the universe, so
  it is standardised across the stocks that have both numbers. Stocks missing
  either are left at None rather than being scored against a mean they did not
  contribute to.
- **Zero spread** (`_z_scores`): a universe where every stock moved identically
  has no spread to divide by; every divergence is then genuinely 0, not
  infinite.

## Consequences

- Replacing a null with 0, `'low'` or an empty list "for simplicity" turns
  "no data" into a false reading on screen: a neutral 0.00 sentiment, a judged
  low impact, a zero move. Keep `impact` optional in `types/stock.ts` and keep
  the frontend joins showing the bare ticker.
- In `feed`, collapsing `None` and `[]` makes "every stock we hold" and "no
  stocks" the same request.
- In `trending`, capping `per_stock` below `limit` makes the client's
  single-ticker request fail validation (422) and the section disappears.
- Moving `story`, `/trending` or `/latest` below `/{news_id}`, or mounting
  events under `/news`, makes those literal routes unreachable.
- Using the catalogue currency in `to_stock` mislabels prices (TSLA as EUR).
- In `stock_graph`, filling buckets without coverage with neutral sentiment
  before correlating pairs price moves with sentiment that was never measured.
- `errorMessage` must handle `detail` being a list, or the reason for a
  validation error is lost.
- Changing a schema in `routes/schemas.py` or `_SORTS` in `db/news.py` means
  changing the mirror in `frontend/src/types` / `newsApi.ts` by hand.
- Moving graph arithmetic into the client puts it outside the tests.
