# Stocky backend

News and prices for the stocks you follow, scraped from free public sources.
No API keys, no accounts, no subscription tiers, and it is a single-user local
tool. FastAPI and Postgres.

Two things it has to do well:

1. **News.** One article per *story*, not fifty copies of the same wire report,
   keeping the most trustworthy outlet's version.
2. **Prices.** One canonical listing per company, in the currency it is
   actually quoted in, refreshed while its market is open, with a month of
   history behind it.

## Getting started

Python 3.12 (torch, if you enable FinBERT, has no 3.13+ wheels here) and
**Postgres 18 or newer**. Surrogate keys default to the built-in `uuidv7()`,
which arrived in 18 and has no extension fallback. `docker compose up` brings
its own; locally:

```bash
createdb stocky            # STOCKY_DB_DSN if it isn't postgres@localhost/stocky
```

```bash
cp .env.example .env      # optional; every key in it is optional too
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
poetry install

python main.py            # API on http://127.0.0.1:5000, docs at /docs
python scheduler.py       # second terminal, optional, background refreshes
```

Tables are created on start and creating them is idempotent, so the API and the
scheduler racing each other is fine. There is no migration framework: the schema
is one `CREATE TABLE IF NOT EXISTS` block in `db/connection.py`, and a column
change means editing that block and applying the `ALTER` yourself.

A brand new database seeds itself from `seed/catalogue.json` on first start, so
local search answers before you have followed anything. It happens only when
`stocks` is empty — an existing catalogue is never merged into — and
`STOCKY_SEED_ON_START=0` turns it off, leaving search to fall straight through
to Yahoo as it always did. To load a file by hand, or a different one:

```bash
python seed_catalogue.py [path/to/catalogue.json]    # idempotent
```

See [The instrument catalogue](#the-instrument-catalogue).

### Coming from the SQLite build

`import_sqlite.py` moves an old `data/stocky.db` across, ids and all:

```bash
python import_sqlite.py [path/to/stocky.db]
```

Run it once, into an empty database. It refuses if the target already holds
rows, because a silent double-import is worse than an error. Delete the script
and the `.db` once you trust the result.

Rows get **new** ids: the old ones were 32-bit integers and the new ones are
UUIDv7, so there is nothing to carry over. Nothing outside the database holds a
news id, so this costs nothing.

### Keys

Surrogate keys are UUIDv7 (`id UUID PRIMARY KEY DEFAULT uuidv7()`), chosen over
v4 because the timestamp sits in the leading bytes: ids sort chronologically,
inserts land at the right-hand edge of the B-tree instead of scattering across
it, and `ORDER BY publish_time DESC, id DESC` stays a meaningful tiebreaker.

One API-visible consequence: `/news/{id}` answers **422** for an unparseable id
where the integer version answered 404. A well-formed id that isn't there is
still 404.

`/health` reports per-host scraper stats, the quickest way to see whether a
source is being throttled or has had its circuit opened; `last_status` is the
host's last HTTP status, or null if it did not answer. It also reports which
sentiment backend is live and whether AI summaries and impact grading are on.

## How the data is obtained

Everything goes through `services/http_client.py`, one adaptive scraper shared
by every source. Per host it reserves a request slot from a rate that ratchets
*up* while responses stay clean and halves the moment a host answers
429/403/503. Only a 2xx counts toward ratcheting up — a 404 is a final answer,
not evidence there is headroom. It obeys `Retry-After`, retries with exponential
backoff and full jitter, opens a circuit breaker after repeated failures, and
presents a stable browser fingerprint per host. Connection reuse is on (HTTP/1.1
— h2's shared hpack table is not thread-safe under the pool), and a five-minute
response cache means several scrapers wanting the same feed in one refresh cost
one request.

Not included: proxy rotation, or anything that defeats an access control rather
than sharing a host's capacity. Where a source pushes back, the answer is
another source.

### News

Eleven sources across fourteen independent operators (up to ten asked for a US
listing, seven for any other), queried concurrently, merged and deduplicated,
so no single company's outage takes the feed down. Spreading the work is also
what keeps it welcome: a polite request or two to each of fourteen operators is
far kinder to each than hammering one.

| Source | Why it's there | Caveat |
|---|---|---|
| Google News RSS | Broadest reach; the only one that can backfill a month | Opaque redirect links |
| Yahoo search JSON | The only free source of thumbnails that costs no extra request | Falls back to generic market news for thin tickers |
| Yahoo per-ticker RSS | Article summaries | Same fallback |
| Bing News RSS | A second search index, and the only one carrying thin non-US tickers | Needs its own query shape |
| Finviz quote page | Real publisher URLs, genuinely curated per ticker | US listings only |
| Nasdaq per-ticker RSS | Wire copy and editorial, on a host nothing else here touches | US only; returns generic news for unknown symbols, so it isn't trusted for `related` |
| SEC EDGAR Atom | The filing itself, so the 8-K lands here before anyone reports on it | US only, opt-in |
| Publisher news sitemaps | MarketWatch, Barron's, Benzinga, Seeking Alpha and The Market Reporter, one fetch each (plus one per part when a publisher splits its file) for the whole watchlist, with exact publish times and the publisher's own ticker tags | Ticker tags are US only; a tag-only match is stored as `related` |

**Bing needs a different query.** Google's
`"Company" OR "TICK stock" OR "TICK shares"` returns a full feed there and an
*empty* one on Bing, which answers a multi-term OR with zero items. Bing gets a
single quoted phrase plus the word `stock`, so the two can't share a query
builder. Its `apiclick.aspx` links carry the real URL in a query parameter, so
unwrapping is free, which means Bing items arrive with the publisher's own
domain and *win* dedup tie-breaks a Google copy of the same story would lose.

**Google's links stay wrapped.** Since the redirect format changed, the
`/rss/articles/CBMi…` payload is an opaque token, not base64, and recovering the
publisher's URL costs a POST per article. The token still redirects correctly in
a browser, so attribution comes from the feed's `<source>` element instead,
mapped to a domain in `services/news/publishers.py`.

**EDGAR is opt-in.** The SEC's fair-access policy requires a contact address in
the User-Agent and enforces it: a UA carrying a repo URL gets a flat 403, and
the same request with an email returns 200. So the source switches on only when
`STOCKY_SEC_CONTACT` is set. Filed titles are useless as-is (`"8-K - Current
report"`), so titles are constructed from company name and form, and routine
insider paperwork (forms 3/4/5, 144) is filtered out.

**GDELT was tried and rejected.** Its worldwide index looks like the obvious way
to cover non-US listings, but the phrase search is too loose: `"shell"` returns
awards shows and retirement advice, and the precise form (`"Shell plc"`) appears
in almost no body copy. With a 20-second TLS handshake and a 429 at one request
per five seconds on top, it cost more latency per refresh than every other
source combined. Bing supplies the non-US reach it was added for.

### Prices

A fallback chain across three operators, so a throttled Yahoo means the next
source picks up rather than the refresh failing. Verified agreeing to the cent
on AAPL, RKLB and SHEL.L.

1. **Yahoo chart v8.** Quote *and* daily history in one request, across two
   hostnames so a throttled one fails over.
2. **Nasdaq quote API.** US listings, real-time during the session. Refuses
   suffixed symbols on purpose: `SHEL.L` is the London ordinary, and Nasdaq
   would answer with the New York ADR at a different price in a different
   currency.
3. **CNBC quote API.** Independent host, global coverage, accepts Yahoo-style
   symbols directly. Its separate daily-bar endpoint is also the history
   fallback (below).

Nasdaq splits a quote into `primaryData` (whatever is trading now) and
`secondaryData` (the regular close once the bell goes). The regular-session
figure wins whenever present. Taking the live block blindly would store an
after-hours print as the day's close and put a point on the chart neither other
source agrees with.

History comes from Yahoo while Yahoo answers. When a quote arrives without
bars and the stored daily series is more than four days behind, a month of
daily bars is fetched from CNBC instead, at most once per stock per UTC day.
They are fetched *unadjusted* and rescaled by the splits already recorded, so
they land on the same scale as the stored rows (`prices._history_backfill`
explains why not CNBC's adjusted bars). The endpoint is unofficial; the live
suite's `test_cnbc_history` is what notices it going.

**Live quotes come from Yahoo's WebSocket price stream**, above the chain rather
than in it (`services/stream.py`). One long-lived connection in the scheduler
process subscribes to every followed stock, keeps the latest regular-session
tick per symbol, and writes them all in one transaction every five seconds. It
writes only the quote row: no snapshots, no bars. The ticks are protobuf,
decoded by hand in `yahoo.parse_pricing` rather than pulling in the protobuf
package for five fields. A follow or unfollow reaches the stream within 15
seconds, which is how often it re-reads the watchlist and re-subscribes.

The poll stays as the fallback, through the database rather than any signal
from the stream. The scheduler ticks every five minutes; once an hour the tick
is a full pass over every stock (daily bars, splits, dividends, snapshots), and
in between it refreshes only stocks whose quote is more than two minutes old. A
dead or mute stream therefore needs no detection: its quotes age, spark keeps
them to the minute, and if spark is gone too the five-minute poll takes them
back. Once every market is shut the in-between
ticks do nothing at all, since a closed market's price cannot move.

Ticks are dropped rather than stored when they are extended-hours (only an
explicit regular-session flag counts, the same rule as Nasdaq's
`secondaryData` above), or when the symbol's minor-unit divisor is not known
to be 1. The stream carries no currency for equities, so the divisor comes from
the last chart call; a London line in pence stays on the poll until the
stream's unit for it has been checked during London hours. A tick whose own
timestamp is more than half an hour old is dropped as well: the server replays
the last tick of a shut market hours or days later with the regular-session
flag still set, and storing one would stamp an old price as fresh. Half an
hour, not a minute, because a delayed exchange streams late by design (Tokyo
ticks arrive 15 minutes old, the same price the chart serves).

**Under the stream, Yahoo's spark endpoint quotes every followed stock each
minute** while a market is open: one request per twenty stocks, quote and hourly
snapshot only. It is the gap-filler for whatever the stream does not feed
(minor-unit lines, a stock still waiting for its divisor, every stock while the
socket is down). Spark is undocumented; if it disappears, those quotes go stale
and the five-minute chain takes over, which is exactly the behaviour before
either was added. Once every market is shut only the hourly pass runs: a closed
market's price cannot move, so polling it is load on someone else's servers for
an unchanged number.

What this costs, honestly:

- Each five-second write fires the `stocks` change notification, so open
  browser tabs re-fetch every five seconds where they did every five minutes.
  That is every query on screen, not only prices: the client invalidates its
  whole cache on each message. With a crypto pair followed it also never
  stops, since that ticks around the clock. `stream.FLUSH_SECONDS` is the knob.
- Today's daily bar lags up to an hour for a streamed stock, since only the
  hourly pass writes bars for it.
- A newly followed stock waits for its first spark or chart call in the
  scheduler process to learn its divisor before it streams: up to a minute
  while a market is open, up to an hour once every market is shut. The backfill
  a follow triggers does not count, because it runs in the API process.
- The stream buys freshness, not load. With spark beneath it an open hour
  costs the same 203 requests for 11 followed stocks as spark alone (264
  before either), and below about six followed stocks it costs more than
  before.
- A spark pass also fires the change notification each minute, twice when
  prices moved, because the snapshots and the quotes commit separately.
- A split's rescale of stored history can trail the post-split quote by up
  to an hour.
- Not yet verified: that pre-market ticks arrive with the session flag absent,
  that the connection holds for hours, any cap on symbols per connection, and
  that every exchange streams. One that does not stays on the poll.

## The instrument catalogue

There is no instrument list to install and nothing to bulk refresh. The
catalogue is whatever has been searched for and followed:

1. `GET /stocks/search` answers from the `stocks` table.
2. If those results don't contain the **exact ticker** searched for, it also
   asks Yahoo search (`symbols.lookup`) and puts those hits first. Nothing is
   stored: search is a pure read, so the table never fills with half-typed
   queries.
3. `POST /watchlist` looks the symbol up again and writes the row, exact ticker
   only. That is the one path that creates a stock.

The trigger in step 2 is a missing ticker, not an empty result, and the
difference is the whole feature. A catalogue holding wrappers — `3SAM` is
"Leverage Shares -3x Short Amazon AMZN", and there are five more like it —
answers a search for `AMZN` with six rows while holding no Amazon at all.
Falling back only on a blank result would hand that user a triple-short ETP and
never ask Yahoo for the company. Hits already stored are skipped by
`short_name` *and* by resolved `yahoo_symbol`, so a stock held as `6RJ0` and
resolved to `RKLB` isn't offered a second time under its Yahoo name.

A database from before this change also holds ~15k instruments from a
Trading212 bulk load, which is why some rows carry local codes like `6RJ0` and a
currency that disagrees with the price. Those keys are gone. The rows are
harmless — resolution corrects them, and step 2 covers whatever they missed.

### The seed file

`seed/catalogue.json` makes local search useful on a cold database. Nothing
depends on it: the app works from an empty catalogue, and loading it, skipping
it, or re-loading it after a rebuild are all fine.

It is built by `build_catalogue.py`, which resolves each row of a local
catalogue through the same `symbols.resolve` the app uses: rank the candidate
listings by exchange, then confirm the winner actually returns a quote.

**This is what makes the file publishable.** The input is a broker's export,
whose instrument codes are its own; the output is keyed on Yahoo's symbol and
carries only Yahoo's symbol, name, type and currency. `CHV` becomes `CVX`,
`ZEG` becomes `AZN`, `WOSG` becomes `WOSG.L` — on the Trading212 export, 64% of
rows resolved to a symbol different from the one they went in as, and the
originals survive only in `data/catalogue_progress.jsonl`, which is local and
gitignored. The several local codes that reach one instrument also collapse
onto a single row, deduplicated on the resolved symbol with the best exchange
rank winning.

One row per line inside the JSON array, so regenerating the file produces a
line-by-line diff rather than one 10,000-symbol blob.

Three things the sweep taught us, all now enforced in the script:

- **`--rate` is the throttle, not `--workers`.** Both pin Yahoo's two hostnames
  to a fixed requests-per-second at start *and* ceiling, so the adaptive rate
  cannot probe upward into the throttling that killed every earlier attempt.
  Workers only hide latency now. Yahoo publishes no limit for these endpoints,
  so the sustainable rate is empirical — calibrate with `--limit 800` and raise
  it a rung at a time while `throttled` stays 0 and the hit rate stays ≥ 90%.
- **An open circuit is waited out, not raced.** An open breaker answers
  instantly with `None`, so a throttle used to burn `MISS_STREAK_ABORT` rows in
  milliseconds and abort a multi-hour run over a 45-second cooldown.
- **Only successes are checkpointed as done.** Misses are written for the record
  but retried on the next run, because the common cause of a miss is throttling
  rather than a ticker that does not exist.

Run it with `STOCKY_SCRAPE_MAX_RETRIES=1`: at the default 3, one throttled URL
produces four consecutive failures by itself, one short of the breaker
threshold.

Resolution keeps the best listing by the exchange hierarchy, which is not always
the primary one: BYD resolves to its thin Vienna line because the ranking puts
European venues above Asian. Fine for pricing, occasionally odd to read.

Only instrument types we can actually price and find news for survive the
lookup (equities, ETFs, funds, indices) — Yahoo will happily also answer with
crypto, FX and futures. Yahoo's `quoteType` is mapped to the catalogue's own
vocabulary (`EQUITY` → `STOCK`) so a fresh row sorts alongside the old ones,
and anything not ticker-shaped is dropped before it can become a `short_name`
inside an outbound scraper URL.

## Exchange normalisation

The same company trades on many venues in many currencies, and the catalogue is
not a reliable guide to which one: the Trading212 rows list TSLA as an EUR
instrument, and a fresh lookup only knows the first listing Yahoo offered. So
listings are resolved against Yahoo search and ranked by exchange in
`services/symbols.py`:

```
US primary → London → XETRA → rest of western Europe → Canada
           → German regional → depositary receipts → everything else
```

The winner is confirmed to actually return a quote before being cached. Two
rules earn their keep:

- Local codes get a second search **by company name**. The Trading212 rows call
  Rocket Lab `6RJ0`, and only a name search surfaces `RKLB` on NASDAQ.
- LSE International Board tickers (they all start with a digit, e.g. `0NCA.L`)
  are demoted. Yahoo labels them plain "LSE", but they are cross-listings that
  barely trade: IVU's London line had 15 daily bars in a month where its XETRA
  line had 23.

Prices are always stored in **major** currency units. LSE quotes arrive in pence
and Tel Aviv in agorot, and a chart that silently mixes 3323.5 with 33.235 is
worse than no chart.

## Deduplication

Identity is a canonical URL hash with tracking parameters stripped, enforced by
a unique index. Near-duplicates are then clustered per stock within ±72 hours,
and each cluster elects a winner by source quality, then by whether it has an
image and a description. A duplicate isn't inserted, but any image or
description the stored row lacks is copied onto it.

Zero-information churn is dropped at ingest, before it reaches storage or a
prompt. Only unambiguous SEO filler qualifies (`services/dedup.py`), because a
loose filter costs real articles.

Articles are tagged `direct` (names the stock) or `related` (sector context that
never names it), so the feed can separate them without discarding either.

On a fresh follow of Shell: **630 articles found, 418 stored**, having dropped
120 duplicate stories, 29 duplicate URLs, 62 off-topic hits and 1 advert.

## Event detection and impact tiers

Deduplication leaves one blind spot: "so what?". Clustering collapses fifty
copies of a wire story into one row, but it cannot tell the 50th rewrite of last
week's news from a genuinely new development, and it can never say "nothing
happened today", which is the answer a busy holder most wants.

So `services/events.py` spends one call per stock per refresh on a single
question: would an investor who already read the last week's coverage learn
anything materially new here? The database is the prior. There is no knowledge
base and no vector store, because what is already stored is what the investor
already knows. Zero events is the expected common answer, not a failure.

Every article in a judged batch comes out with an impact of `high`, `medium` or
`low`: the tier of the event that claimed it, or `low` if none did. Impact is a
coarse tier on purpose. A confidence score or a materiality percentage would be
fake precision, since we have headlines rather than fundamentals, and scraped
publish timestamps are unreliable enough that market-reaction deltas can't be
computed either.

Containment is the design constraint. A refresh has to survive a dead key, a
timeout, a truncated reply and outright nonsense from the model, so every
failure path returns an empty list and logs. Nothing raises. Batches larger than
60 articles are paged, each page judged independently, so one slow or malformed
page costs its own articles a tier and no others.

Cost is controlled upstream rather than here: the churn filter kills filler
before it reaches a prompt, and the call only happens on a refresh that actually
inserted something.

## Sentiment

VADER with a finance lexicon override and phrase collapsing
(`services/sentiment_service.py`). Stock VADER is actively wrong on market
language: it reads "beat" as violence, has no opinion on "downgrade", and scores
"Boeing recalls 200K units after safety probe" as *positive*. The override fixes
the sign on all of those and needs no model download.

Multi-word phrases collapse to single tokens before scoring, because VADER
matches only whitespace-separated tokens and some phrases mean the opposite of
their parts: `dividend` is good news, `cuts dividend` is not.

FinBERT is better on nuanced text and still available:

```bash
poetry install --extras finbert
STOCKY_SENTIMENT=finbert python main.py
```

If it is requested but can't load, the app logs and falls back rather than
failing a refresh.

## Optional AI

Everything above works with no key at all. DeepSeek adds two features, and
neither is load-bearing:

| Feature | Flag | Cost | Without it |
|---|---|---|---|
| Grading new articles for impact | `llm_scraping` | One call per stock per refresh that inserted articles | The same scrape, minus the tiers |
| Summaries on request | `ai_summaries` | One call per click, cached hard | No summarise button |

The flags live in the `app_config` table rather than the environment, because
they answer a different question with a different lifetime. Env vars say what
this deployment is wired up to; these say what the user wants switched on right
now, and that has to change while the app runs and survive a restart. Both
default on, so an install that already has a key keeps behaving as it did before
the flags existed. `GET /config` reads them and `PUT /config` sets either one,
returning the whole resulting state so the client never has to guess.

The two are deliberately independent. Someone switching off the silent
per-refresh spend usually still wants the summarise button to work, which is why
`ai_service.available()` (summaries) and `key_usable()` (the shared plumbing)
are separate questions.

A rejected key is treated as no key. `settings.ai_enabled()` only checks that
the string is non-empty, so an expired key used to leave every refresh paying a
full round trip per stock, up to the 180-second ceiling, to be told 401 again.
The scrape still finished, but an hourly job that took seconds took minutes. So
the first 401 or 403 trips `_key_rejected` and the process stops calling out
until it restarts. 429 and 5xx deliberately do not latch, since those are worth
retrying on the next refresh.

Articles stored while grading is off keep `impact` NULL rather than `low`. NULL
means never judged, so a later refresh can still tier them; `low` means judged
and unremarkable. Collapsing the two would lose the distinction permanently.

The model is env-overridable because DeepSeek retires aliases without warning:
the `deepseek-chat` this once hardcoded went away on 2026-07-24 and every
summary silently started failing. Changing a model should not need a deploy.

## Layout

```
main.py         FastAPI app, loopback only, CORS allow-list
scheduler.py    background jobs, separate process
jobs.py         refreshes, on-follow backfill, rollups
settings.py     all configuration, env-driven
normalize.py    pure date/URL/title helpers, no I/O

db/             one module per table; connection.py owns the schema,
                flags.py owns the runtime feature flags
routes/         stocks, news, watchlist, insights, system
services/       http_client (the shared scraper), symbols, prices, stream, dedup,
                sentiment_service, ai_service, events, news/ (one per source)
tests/          548 tests, no network
```

## API

`/docs` has the full schema. The shape:

| Group | What's there |
|---|---|
| `/stocks` | Search the catalogue, quotes, one stock, its price series |
| `/news` | The feed (`symbols`, `since`, `days`, `sentiment`, `relevance`, `limit`), latest headlines, per-publisher counts, AI summaries |
| `/watchlist` | Follow, unfollow, reorder, force a re-scrape |
| `/insights` | Trending, movers, a stock's daily sentiment series |
| `/config` | Read or set the two AI flags |
| `/health`, `/refresh` | Scraper stats per host; kick a full refresh |
| `/ws` | One push per committed change, so clients can invalidate caches |

Following a stock starts a month-long backfill. Unfollowing keeps the news.

### Security

There is no authentication, which is exactly why the API binds to loopback and
uses a CORS allow-list rather than `*`. An unauthenticated API answering
`Access-Control-Allow-Origin: *` lets any page you visit read and modify your
watchlist. Symbols are validated against a ticker pattern before reaching a
query or an outbound URL, all SQL is parameterised, and column names in dynamic
`UPDATE`s come from a whitelist.

## Configuration

Everything has a working default. No key is required.

| Variable | Default | Purpose |
|---|---|---|
| `STOCKY_DB_DSN` | `postgresql://postgres@localhost:5432/stocky` | Postgres connection string |
| `STOCKY_DB_POOL_SIZE` | `10` | Max pooled connections |
| `STOCKY_HOST` / `STOCKY_PORT` | `127.0.0.1` / `5000` | Bind address |
| `STOCKY_CORS_ORIGINS` | localhost 3000/4173/5173/8080 | Allow-list |
| `STOCKY_BACKFILL_DAYS` | `30` | History pulled for a new follow |
| `STOCKY_QUOTE_REFRESH_MINUTES` | `1` | Spark batch-quote cadence while a market is in session |
| `STOCKY_PRICE_REFRESH_OPEN_MINUTES` | `5` | Chart-chain tick in session, for quotes the stream and spark left stale; also the intraday-bar cadence |
| `STOCKY_PRICE_REFRESH_MINUTES` | `60` | Full chart pass (daily bars, splits, dividends), open or shut |
| `STOCKY_QUOTE_STALE_MINUTES` | `15` | Serve a stored quote under this age, refresh behind the response |
| `STOCKY_NEWS_REFRESH_MINUTES` | `60` | News cadence |
| `STOCKY_NEWS_FAST_MINUTES` | `2` | Fast news lane: sources where minutes matter, such as filings |
| `STOCKY_NEWS_RETENTION_DAYS` | `120` | Articles older than this are pruned |
| `STOCKY_SCRAPE_TIMEOUT` | `12.0` | Per-request timeout, seconds |
| `STOCKY_SCRAPE_MAX_RETRIES` | `3` | Attempts per URL |
| `STOCKY_SCRAPE_CONCURRENCY` | `8` | Total in-flight requests |
| `STOCKY_SCRAPE_CACHE_TTL` | `300.0` | Response cache lifetime, seconds |
| `STOCKY_FETCH_ARTICLE_IMAGES` | `true` | Fetch article images |
| `STOCKY_IMAGE_FETCH_LIMIT` | `12` | Image fetches per stock per refresh |
| `STOCKY_EXTRACT_ARTICLE_BODIES` | `true` | Extract article bodies before scoring |
| `STOCKY_BODY_FETCH_LIMIT` | `8` | Body fetches per refresh |
| `STOCKY_EMBED_MODEL` | empty (off) | Sentence-embedding model for the semantic dedup pass; needs `--extras semantic` |
| `STOCKY_EMBED_SIMILARITY` | `0.82` | Cosine above which two stories are the same ([ADR-0004](../docs/adr/0004-optional-ml-extras.md)) |
| `STOCKY_SCRAPE_IMPERSONATE` | empty (off) | curl_cffi browser fingerprint, e.g. `chrome` ([ADR-0005](../docs/adr/0005-scraper-identity.md)) |
| `STOCKY_SENTIMENT` | `vader` | `vader` or `finbert` |
| `STOCKY_SEED_ON_START` | `true` | Load `seed/catalogue.json` into an empty `stocks` table on startup |
| `STOCKY_SEC_CONTACT` | none | An email address; enables SEC EDGAR |
| `DSEEK` | none | DeepSeek key for AI summaries and impact grading |
| `STOCKY_DEEPSEEK_URL` | `https://api.deepseek.com` | DeepSeek API base URL |
| `STOCKY_DEEPSEEK_MODEL` | `deepseek-v4-flash` | Override when an alias is retired |

The two AI toggles are not in this table on purpose: they live in the database
and are set from the UI or `PUT /config`.

## Background jobs

| Job | Schedule | What it does |
|---|---|---|
| price stream | Continuous, a thread in the scheduler process | Live quotes for followed stocks, written every 5s in session |
| `refresh_quotes` | 1m while a market is open | Spark batch quotes, quote only |
| `refresh_prices` | Hourly, plus 5m while a market is open | Full pass hourly: quotes, daily bars, splits, dividends. In between, the chain for stale quotes only |
| `refresh_news` | Hourly | New articles, images, sentiment, impact grading |
| `aggregate_sentiment` | Daily 22:00 UTC | Rebuild daily rollups |
| `prune` | Daily 03:30 UTC | Retention |
| `backfill_stock` | On follow | A month of prices and news |

## Tests

```bash
createdb stocky_test   # once; STOCKY_TEST_DSN overrides the default
poetry run pytest      # 557 tests, no network access
```

Nothing in the suite touches a third party. The scraper is driven through
`httpx.MockTransport` with an injected clock, so the rate limiter, backoff and
circuit breaker are tested exactly and instantly. Parsers run against captured
payloads; the API runs over a real Postgres, truncated between tests, which is
the point, since a SQLite stand-in would no longer be testing the dialect the
app actually speaks. **The test database is wiped, so never aim `STOCKY_TEST_DSN`
at the real one.**

## Known limitations

Relevance matching is keyword-based, so a company called "Shell" or "Apple"
pulls in the occasional article that merely uses the word, around 0.2% of a
Shell backfill. Tightening it costs more real articles than it saves, so it is
left alone deliberately.

Google News links aren't unwrapped, so those articles link via Google. That
works, but weighs less in dedup tie-breaks. Bing's *are* unwrapped, so a story
arriving from both keeps the attributed copy.

History during a Yahoo outage is coarser. CNBC's bars arrive in batches
roughly every four days, with hourly snapshots drawing the days between; a
split during the outage shows as a cliff at the ex-date until Yahoo reports it,
then heals. Yahoo only reports a split that falls inside the window it is asked
for, and the scheduled refresh asks for five days, so an outage that outlasts
the ex-date by more than that leaves the cliff for good. Sydney (`.AX`) and Auckland (`.NZ`) lines get no fallback history at
all, because Yahoo stamps their daily bars a UTC day early and mixing the two
sources would duplicate or drop a session.

Market hours are approximate. The fast/slow refresh gate uses weekday session
windows with no holiday calendar, so a public holiday costs one wasted cycle. It
can never produce a wrong price, only a redundant request.

Depth is best on US listings, since Finviz, Nasdaq and EDGAR are US only. A
German or London line is covered by Google, Yahoo and Bing, and for thin non-US
tickers Bing is often the only one returning anything. The publisher sitemaps
barely change that: four of the five are US newsrooms, and their ticker tags
are US symbols, so a non-US line only matches a headline that names it.

## License

MIT. See [LICENSE](../LICENSE).
