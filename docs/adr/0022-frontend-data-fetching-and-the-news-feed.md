# ADR-0022: Frontend data fetching and the news feed

- Status: accepted
- Date: 2026-12-05
- Code: `frontend/src/App.tsx` (`queryClient`), `frontend/src/services/api.ts` (`BootKey`, `takeBoot`, `ApiOptions.boot`, `apiFetch`), `frontend/src/services/insightsApi.ts` (`getMovers`), `frontend/src/services/newsApi.ts` (`symbols`, `q`, `sector`), `frontend/src/services/watchlistApi.ts` (`addToWatchlist`), `frontend/src/hooks/useStockNews.ts` (`FeedFilter`, `bootable`, `trendingQuery`, `useTrendingNews`, `PER_SOURCE`, `useLatestNews`, `useNewsRiver`), `frontend/src/hooks/useAppConfig.ts`, `frontend/src/hooks/useGraphs.ts` (`STALE_TIME`), `frontend/src/hooks/useInsights.ts` (`useMovers`), `frontend/src/hooks/useSentiments.ts`, `frontend/src/hooks/useWatchlist.ts` (`useWatchlist`, `removeMutation`), `frontend/src/pages/Home.tsx` (`shownUrls`, `pinned`, search mode), `frontend/src/components/NewsRiver.tsx` (`useMinimumDuration`, `observer`, `articles`), `frontend/src/components/SearchBar.tsx`, `frontend/src/components/TrendingNews.tsx`, `frontend/src/hooks/useStockNews.test.ts`, `frontend/src/services/newsApi.test.ts`

## Context

The API is local, so requests are fast (a page of 50 comes back in about
20ms) and a failed request means the backend is down. The browser only ever
holds the page of articles it has fetched (~50), while the database holds far
more. The home page has three news sections (Trending, Latest, and the "More
news" river) that overlap in content. The front page is painted before the
bundle boots, and everything above the fold arrives over the network after
first paint.

## Decision

### Server state lives in react-query; the server is the source of truth

- **Retry once** (`App.tsx` `queryClient`): the API is local, so a failed
  request means the backend is down; retrying once surfaces that quickly
  instead of hanging.
- **Watchlist** (`useWatchlist`): it used to live half in localStorage and half
  in the API depending on whether a token existed. With no accounts there is
  one source of truth, so mutations simply invalidate the query. Adding also
  kicks a background backfill server-side (`addToWatchlist`: a month-long
  price and news backfill), so prices and the first articles for a new stock
  land a few seconds later, hence the delayed refetch. Removal
  (`removeMutation`) is optimistic: it is instant and trivially reversible.
- **AI toggles** (`useAppConfig`): owned by the server so they survive a reload
  and apply to the scheduler as well as this tab. The PUT returns the whole
  resulting config, so the response is written straight into the cache rather
  than invalidating and asking again: the server already told us the answer.
  The config only ever changes because someone in this app changed it, and
  that path writes the cache itself. `config` is undefined until the first
  load. Callers render the toggles from it rather than from a local mirror, so
  a failed write snaps the switch back to what the server actually holds
  instead of lying about it.
- **Pinned tickers** (`Home.tsx` `pinned`): ad-hoc quote watching in the rail.
  Session state on purpose: a pin is a temporary look at a ticker, not a change
  to what gets followed and scraped, so it is deliberately not persisted
  anywhere.

### Share responses through the query cache instead of re-requesting

- **Graphs** (`useGraphs.ts` `STALE_TIME`): both graph queries are pure server
  aggregates over data that only changes when the scraper runs, so they are
  cached for a minute rather than refetched on every timeframe toggle. Flicking
  30d → 90d → 30d should be instant the second time.
- **Movers** (`useMovers`): everything the Trending Tickers panel needs; gainers
  and losers are the two halves of the same ranked list, so one request covers
  both.
- **Sentiments** (`useSentiments`): reads the same `/insights/movers` response
  the right rail already fetched, so showing a score beside every ticker on the
  page costs no extra request.
- **Shown URLs** (`Home.tsx` `shownUrls`): uses the same query keys the two
  sections use, so it reads their cached results rather than issuing requests
  of its own.

### Boot preload from index.html (`api.ts` `takeBoot`, `useStockNews.ts` `bootable`)

`index.html` starts the above-the-fold requests before the bundle boots
(`BootKey`). `ApiOptions.boot` serves the first call from that preload if it is
still unclaimed.

- The preload is only valid while the app is pointed at the origin the preload
  used, and only for the first render. After that the query has real params
  and has to ask the server itself (`takeBoot`).
- Only the untouched first render may claim it (`bootable`). The preload fires
  before React boots and hard-codes the default query string, so handing it to
  a filtered view would answer a search with the unfiltered feed: right shape,
  wrong articles, and no error to notice it by.
- `getMovers` defaults must match index.html's preload query, or `boot` would
  hand back a response the caller did not ask for.
- A failed preload is not a failed request: `apiFetch` falls through and asks
  properly.

### Every filter, search and sort resolves server-side (`FeedFilter`, `newsApi.ts`, `SearchBar`)

All four `FeedFilter` fields resolve server-side. That is the whole point: a
search or a sort applied in the browser can only ever see the page already
loaded, so it would silently mean "sort these fifty" while looking like "sort
everything". A client-side search could only ever match the ~50 articles
already fetched, while looking like it searched everything stored. The same
holds for every control in `SearchBar`.

- `symbol` / `symbols`: a single ticker, across the entire news table, not just
  the watchlist. A ticker you don't follow still returns whatever is stored for
  it. Omit `symbols` to get the whole watchlist's feed in one call; no symbols
  means "the watchlist", which the backend assembles itself, so the param is
  omitted entirely when nothing is filtered.
- `query` / `q`: free text, matched against headline, summary and ticker. An
  empty search is dropped rather than sent as `q=`: `q=` would be a search for
  the empty string, and omitting it is the difference between "no filter" and
  "match nothing".
- `sector`: sector or industry name, matched against either column. It narrows
  the lead section too: a filter that reordered the feed but left the hero on
  an unrelated stock would read as the filter having failed.
- `offset`: `apiFetch` skips undefined/null/'', so 0 must be sent as a real
  value, or the first page would silently become "no offset" and any later
  change to the default would go unnoticed.

The tests in `newsApi.test.ts` pin each of these.

### Search mode (`isSearching`, `Home.tsx`)

A search replaces the curated sections with one ranked result list. Keeping
Trending and Latest on screen would show three lists where two ignore the
search. The river doubles as the results list, and a search is its own
complete list, with nothing above it to repeat.

### Trending (`trendingQuery`, `useTrendingNews`, `TrendingNews`)

Trending's defaults are tuned for the unfiltered feed, and both starve it once
the reader picks a ticker. `perStock: 3` exists to stop one heavily-covered
name owning the section, but filtered to that one name it *is* the section, so
the cap becomes the only thing keeping the column short. `days: 2` is the same
story: across the whole watchlist two days is plenty of material; for a single
ticker it can be one article and a lot of white space. Filtered, fill the
section first (in code: `perStock: TRENDING_LIMIT`, `days: 14`); Latest below is
free to repeat anything that lands in both. The real failure, pinned by
`useStockNews.test.ts`: one article in Trending and a column of white space,
while the same ticker had plenty stored. The backend side of this is ADR-0020
(`per_stock` bounded by `limit`).

`useTrendingNews` is not keyed on sort: this section's order *is* the price
move, which is what the heading promises. Nor on query: a search hides it
entirely.

`TrendingNews`: the server falls back to older news, and to unpriced stocks,
before it returns nothing, so an empty section means the table is genuinely
empty, not that the ranking starved. The placeholder is sized to the loaded
section, not to a token grey box. Everything here arrives over the network
after first paint, so an undersized skeleton buys a fast paint and pays for it
in layout shift.

### Latest: diversity caps (`PER_SOURCE`, `useLatestNews`)

Recency is the right ordering and a terrible column on its own. One filing
wire posts a near-identical "X acquires N shares of NVIDIA" story every few
minutes, so a straight `ORDER BY publish_time` fills the whole column with one
publisher covering one ticker. The real failure: marketbeat posts a
near-identical NVDA holdings story every few minutes, and straight recency
showed ten of them in a row. Capping each source keeps the ordering intact and
the column readable.

Filtering to one ticker makes the per-symbol cap self-defeating: it would trim
the very column the reader just asked to see, so it is lifted when filtered
(tested in `useStockNews.test.ts`). Like Trending, Latest is defined by its
ordering: "Latest" sorted by sentiment would be a mislabelled list, so it does
not follow the sort control.

### The river: offset paging (`useNewsRiver`, `NewsRiver`)

"More news": one article per row, paged forever. It doubles as the results
list when a search is running, which is why the heading is a prop of state
rather than a constant.

- The server pages by offset over a total ordering, so the only way to run out
  is for the database to actually be exhausted: a short page is the end, not a
  hiccup.
- It deliberately starts at offset 0 rather than skipping past the sections
  above it. Latest fetches `LATEST_FETCH` articles and prints a filtered subset,
  so an offset large enough to avoid repeats would also make everything it
  filtered out unreachable: articles the database has and no scroll could ever
  reach. Overlap is removed by url at render time instead (`shownUrls`), which
  costs nothing and cannot hide anything.
- Every filter field is in the query key: changing the sort has to refetch from
  offset 0 rather than append differently-ordered rows to the pages already
  held.
- The end is judged from the raw page (`getNextPageParam`), never from the
  de-duplicated view: a page that is short only because its rows appeared
  above would otherwise stop the river early.
- The "empty" message only shows once paging has actually finished: an early
  page can be entirely filtered out by `shownUrls` while more are still coming.
- **Triage per page** (`articles`): each page is triaged as it arrives (high
  impact to the top of its own batch), then the batches are concatenated in
  arrival order. Sorting after the flatten would reorder stories the reader has
  already scrolled past every time a new page lands.
- **Load trigger** (`observer`): the `IntersectionObserver` uses
  `rootMargin: '120px 0px'`, so it fires when the sentinel comes within 120px
  of the viewport, rather than 800px early as it used to. The earlier trigger
  made the next batch arrive before the reader could reach the end, so the
  list simply never appeared to load, which is the thing that reads as
  jarring, not the wait.
- **Spinner floor** (`useMinimumDuration`, 400ms): a page of 50 comes back in
  about 20ms, so the spinner would mount and unmount inside a single frame and
  the list would appear to jump. This keeps it on screen long enough to read as
  loading. It delays nothing: the articles render the moment they arrive, only
  the spinner lingers.

## Consequences

- Handing the boot preload to anything but the untouched default render
  answers a filtered view with the unfiltered feed, silently. Changing the
  default query in `getMovers` (or the news defaults) without changing
  `index.html` does the same. Treating a failed preload as a failed request
  breaks the first render for no reason.
- Moving any filter, search or sort into the browser makes it operate on the
  ~50 loaded articles while looking like it covers everything stored.
- Restoring `perStock: 3` / `days: 2` for a filtered Trending brings back one
  article and a column of white space.
- Keying Trending on sort, or applying the sort to Latest, mislabels the
  section.
- Removing `PER_SOURCE` lets one filing wire own the Latest column; keeping the
  per-symbol cap when filtered trims the column the reader asked for.
- Starting the river past the sections above it makes articles unreachable;
  dropping any filter field from its key appends differently-ordered rows;
  judging the end from the de-duplicated page stops it early; showing "empty"
  before paging finishes shows it while articles are still coming; sorting
  after the flatten reorders what the reader already passed.
- Widening the observer's `rootMargin` back toward 800px makes loading
  invisible again, which read as jarring.
- Turning the watchlist mutations into local state reintroduces a second
  source of truth; dropping the delayed refetch after an add leaves a new stock
  with no prices or articles until something else refetches.
- Known limits (ponytail):
  - `PER_SOURCE` is caps, not similarity clustering. If a second wire starts
    doing the same thing under rotating domains, this stops working and the fix
    belongs in `services/dedup.py`, not here.
  - `useMinimumDuration` is a fixed floor, not a fade. If the API ever gets slow
    enough that the floor stops mattering, delete it rather than tuning it.
