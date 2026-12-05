# ADR-0015: Symbols, catalogue and search

- Status: accepted
- Date: 2026-12-05
- Code: `backend/services/symbols.py` (`_EXCHANGE_RANK`, `_NAME_MATCH_FLOOR`, `_DERIVATIVE_MARKERS`, `_INTL_BOARD_PENALTY`, `score_candidates`, `resolve`, `_CATALOGUE_TYPE`, `lookup`), `backend/normalize.py` (`_SYMBOL_OK`), `backend/build_catalogue.py` (`NAME_FLOOR`, `KEEP_TYPES`, `pending`, `MISS_STREAK_ABORT`, `work`, `write_json`), `backend/seed_catalogue.py` (`seed`, `seed_if_empty`), `backend/db/stocks.py` (`search_stocks`), `backend/db/news.py` (`get_news`), `backend/routes/stocks.py` (`_SEARCH_LIMIT`, `search`), `backend/routes/watchlist.py` (`add`), `frontend/src/components/SearchBar.tsx` (`tickerOptions`, `SearchBar`), `frontend/src/types/stock.ts` (`sector`, `industry`, `Sector`), tests in `backend/tests/test_api.py`, `backend/tests/test_seed.py`

## Context

The catalogue's `short_name`s are often local codes rather than the ticker
people know: `6RJ0` is Rocket Lab's German line, and its US listing only turns
up when you search the name. Tickers collide across exchanges (APP.AX is Appen
Limited, not AppLovin), and the same company trades on venues with very
different liquidity. Yahoo is the resolver, and Yahoo throttles: a throttled
Yahoo answers everything with nothing.

Search moved from SQLite to Postgres, and SQLite's `LIKE` was case-insensitive
for ASCII where Postgres's is not.

## Decision

### Resolving a listing (`backend/services/symbols.py`)

- `score_candidates` ranks by exchange hierarchy first, then by confidence it
  is the right company.
- `_EXCHANGE_RANK`: lower rank wins; codes are Yahoo's `exchange` field. US
  primary listings rank first (deepest liquidity, and the currency everything
  else gets compared against), then Frankfurt XETRA (the German venue with real
  volume), then the German regional exchanges (same company, a fraction of the
  volume).
- `_INTL_BOARD_PENALTY`: every ticker on the LSE International Board starts
  with a digit (0NCA.L is IVU Traffic Technologies' London line). Yahoo labels
  these plain "LSE", but they are cross-listings of a foreign primary and barely
  trade: IVU's London line had 15 daily bars in a month where its XETRA line had
  a full set. They rank below the real European venues.
- A matching *base* symbol (SHEL.L for SHEL) is not enough on its own: the name
  has to agree, or the symbol has to match exactly.
- `_NAME_MATCH_FLOOR` (55): below this the Yahoo hit is probably a different
  company that happens to share a ticker.
- `_DERIVATIVE_MARKERS`: leveraged/inverse wrappers are not the underlying. If
  our catalogue name has none of these but a candidate does, it is the wrong
  instrument.
- Sector comes free with resolution: Yahoo's search payload already carries the
  classification, so there is no second request and no `quoteSummary` call
  (that one now demands a crumb). Funds and indices return null for both
  `sector` and `industry`; only equities are classified.
- `resolve`: anything below a US primary is worth one more search by company
  name, because of local codes like `6RJ0`. The pick is then confirmed to
  actually return prices; if not, resolution falls through the ranking.
- `_CATALOGUE_TYPE` maps Yahoo's `quoteType` vocabulary to the catalogue's, so a
  looked-up row sorts and filters next to stored ones. `STOCK` is what
  `search_stocks` ranks first and what the sector panels expect.
- `lookup` runs `valid_symbol` on what it returns, because these become
  `short_name`s and a `short_name` ends up interpolated into outbound scraper
  URLs. `_SYMBOL_OK` in `backend/normalize.py` allows a leading `^` because that
  is how Yahoo names indices (^GSPC, ^FTSE), and index funds are part of what
  this tracks.

### Building the catalogue (`backend/build_catalogue.py`)

- `NAME_FLOOR` (85), not `resolve`'s 55. 55 is right when resolving one known
  stock and you can eyeball the answer. This sweep is unattended and its output
  ships, so a non-exact ticker has to look much more like the same company
  before it is believed.
- `KEEP_TYPES` (`STOCK`, `ETF`, `FUND`, `INDEX`): what the price and news
  pipeline can actually work with.
- `pending`: only successes count as done. A miss is usually transient (Yahoo
  throttles, the scraper's circuit opens, and every lookup behind it comes back
  empty), so treating misses as permanent poisons the run that recorded them
  and every resume after it. Re-asking about a genuinely dead ticker is much
  cheaper than silently losing thousands of live ones. A cancelled lookup in
  `work` is likewise not an answer.
- A trial run takes a random sample, not the first N. The catalogue is ordered
  by symbol, so its head is entirely numeric-prefixed European codes (`02G`,
  `100H`, `123F`), and a slice of that says nothing about how the sweep will do
  on the tickers anyone actually searches for.
- `MISS_STREAK_ABORT` (40): the sweep cannot tell a throttled Yahoo from a row
  that genuinely has no listing. That many misses in a row means it is the
  connection, not the data: stop and let someone lower `--workers` rather than
  burn through 14k rows recording garbage.
- `write_json` writes one instrument per line. It is still a plain JSON array,
  but a regenerated file diffs row by row instead of as one 10,000-symbol blob.

### Seeding (`backend/seed_catalogue.py`)

- `seed`: an absent currency reaches the DB as NULL, not `""`, because `""`
  would win over the quote's own currency in `to_stock`.
- `seed_if_empty` passes `CATALOGUE` explicitly rather than relying on `seed`'s
  default: a default argument binds at definition time, so overriding the
  module's `CATALOGUE` would be silently ignored.
- Re-seeding does not disturb a followed stock: the name is refreshed from the
  file, but its resolution (`yahoo_symbol`) and its quote survive
  (`TestSeedCatalogue.test_seeding_does_not_disturb_a_followed_stock`).

### Text search (`backend/db/stocks.py` `search_stocks`, `backend/db/news.py` `get_news`)

- `ILIKE`, not `LIKE`: SQLite matched ASCII case-insensitively, Postgres does
  not, so a plain port would have quietly made every search case-sensitive.
  "tesla" has to keep finding TSLA.
- News search escapes wildcards: a user searching "100%" must not get every
  article back. `ESCAPE` makes `\%` and `\_` literal.

### Stock search route (`backend/routes/stocks.py` `search`)

- Stored hits and Yahoo hits are concatenated, so `_SEARCH_LIMIT` (25) caps the
  total. It matches the default limit `db.stocks.search_stocks` applies on its
  own.
- Yahoo hits already stored are skipped by `short_name` *and* by resolved
  symbol: Rocket Lab is stored as `6RJ0` resolved to `RKLB`, and offering both
  would let someone follow the same company twice.
- Yahoo's relevance ordering is kept: it puts the underlying above the
  derivatives, which is the whole point of asking it.

### Following a stock (`backend/routes/watchlist.py` `add`)

- Exact ticker only: the search fallback offers Yahoo's fuzzy hits, but
  following one must store the instrument that was asked for.
- Exchange and currency are left to the backfill's resolution pass, which ranks
  listings properly rather than trusting the first hit. A newly followed,
  unstored instrument is added with `yahoo_symbol` NULL; resolution is the
  backfill's job.

### Sectors and the search bar (`frontend/src/types/stock.ts`, `frontend/src/components/SearchBar.tsx`)

- `sector` is Yahoo's coarse bucket, e.g. "Industrials"; null for funds and
  indices. `industry` is Yahoo's precise bucket, e.g. "Aerospace & Defense".
- `Sector` is one filterable sector. `level` is `'group'` for Yahoo's eleven
  coarse buckets and `'industry'` for the precise ones. Both are offered,
  because "Industrials" is too broad to mean space and "Aerospace & Defense" is
  too narrow to browse.
- In the sector `<select>`, industry options are indented so the precise
  industries read as children of the coarse buckets they sit under, in a plain
  select.
- `tickerOptions` is filtered client-side rather than through `/stocks/search`:
  this list is the watchlist, which is already loaded, and it must stay the
  watchlist. The catalogue holds 15k instruments with no stored news between
  them.

## Consequences

- Trusting a base-symbol match, or lowering `_NAME_MATCH_FLOOR`, resolves
  SHEL-like tickers to unrelated companies (APP to Appen).
- Dropping `_INTL_BOARD_PENALTY` picks near-dead London cross-listings over the
  real venue, and charts come out with a handful of bars.
- Lowering `NAME_FLOOR` to `resolve`'s 55 ships wrong mappings in the
  catalogue, with nobody looking.
- Recording misses as done in `pending`, or removing `MISS_STREAK_ABORT`, lets
  one throttled stretch silently drop thousands of live tickers.
- Replacing `ILIKE` with `LIKE`, or dropping `ESCAPE`, makes search
  case-sensitive or lets `%` match everything.
- Removing `^` from `_SYMBOL_OK` drops indices; loosening it further lets
  arbitrary text into scraper URLs.
- Seeding `""` for currency overrides real quote currencies; reverting to
  `seed`'s default argument silently ignores a patched `CATALOGUE`.
- Dedup in `search` by `short_name` alone offers the same company twice;
  letting `add` follow a fuzzy hit stores the wrong instrument.
- Sending `tickerOptions` through `/stocks/search` turns the watchlist filter
  into a 15k-instrument catalogue search full of stocks with no news.
- Known issue: the industry indent in `SearchBar` is two plain ASCII spaces.
  Browsers collapse leading spaces in `<option>` text, so the indent most
  likely never renders and industries look like peers of their groups.
  Non-breaking spaces (`  `) would fix it.
