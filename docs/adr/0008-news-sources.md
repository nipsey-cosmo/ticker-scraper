# ADR-0008: News sources: routing, lanes and per-source quirks

- Status: accepted
- Date: 2026-12-05
- Code: `backend/services/news/__init__.py` (`FAST_SOURCES`, `collect`, `refresh`, `backfill`, `refresh_watchlist`), `backend/services/news/google_news.py` (`_EDITIONS`, `_parse`), `backend/services/news/bing_news.py` (`parse`), `backend/services/news/publishers.py` (`_REPUBLISHED_ON`, `domain_for`), `backend/services/news/finviz.py` (`_MARKET_TZ`, `parse`), `backend/services/news/rns.py` (`_ANNOUNCEMENT`, `parse`), `backend/services/news/sitemaps.py` (`_FEEDS`, `_US_PREFIXES`, `_NOT_LISTINGS`, `_MAX_AGE`, `_MAX_PARTS`, `read`, `parse`, `_tickers`), `backend/services/news/extract.py` (`_MIN_CHARS`, `_MAX_CHARS`), `backend/routes/system.py` (`health`), `backend/tests/test_news_parsers.py` (`RNS_INDEX`, `SITEMAP_N`), `backend/tests/test_news_sources.py` (`BING_RSS`, `TestCollectionAccounting`, `TestFastLane`), `backend/tests/test_live_sources.py` (`TICKER`, `TestNewsSources`)

## Context

No single news source covers every stock. Some only carry US listings, some
only London, some are per-ticker queries and some are one shared pull that
serves the whole watchlist. Each scraped source has its own formatting quirks
(title suffixes, redirect-wrapped links, zone-less timestamps, ambiguous
tickers) that, left alone, break dedup, relevance or ranking. A scraper whose
selector has gone stale still answers 200 and contributes nothing, so silence
from a source has to be distinguishable from "this source was not asked".

## Decision

### Routing by listing (`news/__init__.py` `collect`)

Every stock asks:

- **Google News.** The only source that can reach back more than a few days,
  so it does the backfill (`fetch_backfill` when `days > 3`).
- **Yahoo search, Yahoo RSS, Bing News.**
- **The wires.** Not per-ticker and not US-only: one pull of the firehose
  serves every stock, and the wires carry European issuers the US sources
  never see.
- **The publisher sitemaps.** Also one shared pull, also asked for every
  stock. Only the ticker-tag half of the match is US-only: a tagged `BA` is
  Boeing, so BAE's `BA.L` is matched on its name and nothing else.

US listings only:

- **Finviz, Nasdaq and EDGAR** only carry US listings.
- **EDGAR declines itself when no contact address is configured** (ADR-0005).
  Left to run it would report as a source that answered with nothing, which is
  the exact signal a dead scraper gives, so the skip is recorded by name
  instead.
- **EDGAR full-text search is deliberately not in `FAST_SOURCES`.** A filing
  naming somebody else's supplier is not a minutes-matter event, and the
  full-text index is a heavier query than a submissions lookup, so it rides
  the hourly lane only (ADR-0009).

Non-US listings only:

- **RNS** is EDGAR's opposite number, so it is gated the same way and on the
  same test, inverted. A New York listing files with the SEC, not the LSE, and
  asking for its RNS announcements is asking for nothing; for a US listing RNS
  is recorded as skipped rather than asked
  (`test_a_us_listing_asks_every_source`).

### Two lanes (`FAST_SOURCES`)

The two-minute lane carries the two sources that carry the announcement
itself rather than somebody's write-up of it: SEC EDGAR filings and the
wires. Both are minutes ahead of the rest, and both are cheap: a filing check
is one JSON body, and the wires are one shared pull for the whole watchlist.

A source outside the current lane is neither fetched nor recorded as
skipped: it was not asked because this is not its turn, which is not the same
as being unavailable. `TestFastLane.test_a_source_outside_the_lane_is_not_recorded_as_skipped`
uses a London listing: EDGAR is genuinely skipped, the rest are just not in
this lane. The wires are not US-gated: a London listing is exactly what they
cover that Finviz, Nasdaq and EDGAR never will.

The fast lane finds nothing on most ticks for most stocks, so `refresh` only
logs "no source returned anything" on the hourly lane; saying so every two
minutes per stock buries the hourly lane's output.

### Per-source yield telemetry (`collect`, `routes/system.py` `health`)

Yields are counted per source inside `collect`, not after the merge in
`refresh()`: once the lists are concatenated there is no telling which source
produced what, and a source returning nothing leaves no trace at all in the
merged result. `/health` shows what each source actually returned, which the
per-host HTTP counters cannot show: a scraper whose selector has gone stale
answers 200 every time and contributes nothing.

### The refresh pipeline (`refresh`, `backfill`, `refresh_watchlist`)

- **Body extraction runs before scoring and before the event pass**, so both
  read the article instead of its headline. Best-effort, like images: a failed
  extraction leaves the row exactly as stored.
- **The fast lane skips bodies and images.** Both cost a fetch per article and
  a filing carries no image, so the fast lane stores and moves on. Pruning is a
  daily concern either way.
- **Backfill does not detect events** (`detect_events=False`). A month of
  history is not "new events"; judging it would spend tokens announcing last
  month's news. The next hourly refresh takes over.
- **Cross-stock story linking runs after every stock, never per stock.** A
  cross-stock link needs the other stocks' rows to already be there, so
  linking inside the loop would only ever connect the tickers that happened to
  refresh first. It is cheap enough to run on the fast lane too: a filing
  naming two of your holdings is exactly the story worth connecting the minute
  it lands.

### Article body extraction (`news/extract.py`)

- **`_MIN_CHARS` = 200.** Below this it is not an article. trafilatura falls
  back to the raw text of whatever it was given, so a consent wall, a paywall
  stub or a bare "403 Forbidden" comes back looking like a successful
  extraction, and would then be scored as the article's sentiment.
- **`_MAX_CHARS` = 4000.** Enough for the lead and the paragraphs that carry
  the numbers. Whole articles would bloat the rows and neither consumer reads
  past the first few hundred characters anyway.

### Per-source quirks

- **Google News** (`google_news.py`). `_parse` strips the `" - Outlet"` Google
  appends to every headline, once, so the stored title is clean and dedup
  compares like with like. `_EDITIONS` holds the en-US and en-GB editions:
  same corpus, different editions. Rotating the edition across windows spreads
  load over two cache keys and surfaces slightly different outlet mixes.
- **Bing** (`bing_news.py`, `publishers.py`). Bing wraps every link in an
  apiclick redirect that carries the real URL in a query param, and attributes
  republished stories as "<publisher> on MSN" (e.g. "The Motley Fool on
  MSN"). An unwrapped link already carries the true domain; `parse` falls back
  to the publisher name only when unwrapping failed. `_REPUBLISHED_ON` strips
  the aggregator suffix (`on MSN|Yahoo|AOL|Flipboard`) before the lookup: the
  original publisher is the useful half, it is what ranks and what dedup
  should match.
- **Publisher domains** (`publishers.py` `domain_for`). Unknown publishers get
  no domain rather than a guessed one: a wrong domain would corrupt source
  ranking, an empty one just means "average source", which is the honest
  default.
- **Finviz** (`finviz.py`). Timestamps are US market time with no zone marker
  on the page, hence `_MARKET_TZ` = `America/New_York`. Rows after the first of
  a day carry a time only, so `parse` carries the date forward. A
  finviz.com-hosted item is Finviz's own copy; prefer the publisher name read
  off the row.
- **RNS via Investegate** (`rns.py`). `_ANNOUNCEMENT` matches
  `/announcement/<source>/<company-slug>--<ticker>/<headline-slug>/<id>`; the
  ticker is optional, as a few issuers are listed without one. The company
  comes from the URL slug, never the anchor text: which of the two the anchor
  holds depends on the listing (the archive shows the company, the per-source
  index shows the headline), but the slug is the same on both, so the link is
  the thing to trust. Titles are built company first (`"{company} ({ticker}):
  {headline}"`), because that is what the relevance filter and the dedup key
  both need to see. The ticker rides along when the URL named one: an LSE
  ticker in the title is what lets a watchlist entry stored as `PINE.L` match.
- **Publisher sitemaps** (`sitemaps.py`).
  - `_FEEDS`: MarketWatch skips `/data-news/` (automated copy: price moves and
    filings written by a bot). Seeking Alpha skips `/article/` (contributor
    opinion, half the file); `/news/` is the newsroom. The Market Reporter is
    UK and has no tickers at all: it is matched on the name in the title.
    Barron's and Benzinga are taken whole.
  - `_US_PREFIXES`: exchange prefixes that mean a US listing. `ARCA`, `BATS`
    and `OTCMKTS` are how Benzinga and Seeking Alpha write NYSE Arca, Cboe BZX
    and OTC Markets.
  - `_NOT_LISTINGS` = `{"COMP"}`. Barron's writes the Nasdaq Composite as a
    bare `COMP`, which is also Compass Inc's NYSE symbol, so a Compass holder
    would get every index story. One collision, found by reading one day of
    tags. Another one goes here too; past a handful, keep a list of each
    publisher's index codes.
  - `_MAX_AGE` = 3 days. A news sitemap promises two days. MarketWatch's ran to
    a month, which would feed `prepare` old stories that sort as new to a
    freshly followed stock.
  - `read` follows a sitemap index one level. MarketWatch's address served one
    file of 908 entries when the golden cases were recorded on 2026-12-05, and
    an index of two files, 1000 and 381 entries, on 2026-12-12. While indexes
    were not followed, a split lost the publisher without an error. Only parts
    on the publisher's own host are read, so a feed cannot send the scraper to
    a host nobody approved, and an index inside an index is not followed.
  - `_MAX_PARTS` = 4. Each part is one more request per hourly pull for the
    whole watchlist, never per stock; MarketWatch's two make three requests.
    The cap bounds what a feed that grows can cost, and going over it is
    printed.
  - `parse` rejects any root that is not a `urlset`: an index, or a bot check
    that happened to parse as XML.
  - `_tickers` strips both halves of a tag: `"NYSE: S"` is the same tag as
    `"NYSE:S"`. Unstripped it became `" S"`, which matches no stock.

### Fixtures and live tests

- `test_news_parsers.py` `RNS_INDEX` is synthetic, not captured.
  Investegate's terms cover their content, and this repo is public, so the
  fixture reproduces the *shape* of the listing (the permalink structure and
  the relative timestamp) without carrying anybody's announcements.
  `SITEMAP_N` is synthetic for the same reason: these are publishers'
  headlines, and their terms were never read. The shapes are the real ones:
  CNBC's `n:` prefix, everyone else's `news:` with an `image:` block after
  the article.
- The live check that the real pages still have these shapes is
  `test_live_sources.py`, which is opt-in. Its `TICKER` is liquid, US-listed
  and covered by everything: a quiet ticker would make an empty result
  ambiguous, which is exactly what these tests exist to avoid.
  `test_sec_edgar_full_text` does not use `_plausible`: a week with nobody
  naming Apple in a 10-K is a real answer, so it asks whether the index
  answers, not whether it hit.

## Consequences

- Asking EDGAR for non-US listings or RNS for US listings is asking for
  nothing, and pollutes the source-yield record with false "dead source"
  signals. Letting EDGAR run without a contact address does the same.
- Moving EDGAR full-text into `FAST_SOURCES` runs a heavy query every two
  minutes for events that are not minutes-matter.
- Counting yields after the merge loses the per-source signal `/health` needs
  to spot a stale selector.
- Moving extraction after scoring makes sentiment and events read headlines
  only. Dropping `_MIN_CHARS` lets consent walls and "403 Forbidden" stubs be
  scored as articles.
- Detecting events during backfill spends tokens announcing last month's
  news.
- Linking stories inside the per-stock loop only connects whichever tickers
  refreshed first.
- Removing the Google " - Outlet" strip or Bing's "on MSN" strip breaks dedup
  and source ranking for those stories.
- Treating Finviz times as UTC shifts every Finviz story by four or five
  hours.
- Taking the RNS company from the anchor text gives the headline as the
  company on the per-source index.
- In `sitemaps.py`: removing `COMP` from `_NOT_LISTINGS` sends every index
  story to Compass holders; loosening `_MAX_AGE` to the feed's own window lets
  MarketWatch's month of stories in as new; not stripping tags makes
  `"NYSE: S"` match nothing; matching sitemap tickers for non-US listings
  sends Boeing stories to BAE; calling `parse` on a feed address instead of
  `read` loses MarketWatch whenever its file is split; raising `_MAX_PARTS` or
  following parts on another host lets a publisher's file decide how many
  requests we make and to whom.
- Replacing the synthetic fixtures with captured pages puts third-party
  content in a public repo.
