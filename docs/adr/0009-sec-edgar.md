# ADR-0009: SEC EDGAR filings source

- Status: accepted
- Date: 2026-12-05
- Code: `backend/services/news/sec_edgar.py` (`_MAX_SCAN`, `_MATERIAL_FORMS`, `_INSIDER_FORMS`, `_FULLTEXT_FORMS`, `fetch`, `parse_data`, `full_text`, `parse_full_text`), `backend/tests/test_news_sources.py` (`SEC_SUBMISSIONS`, `SEC_TICKERS`, `TestInsiderCounters`, `TestEdgarFullText`)

## Context

Every other news source is somebody's write-up of an event. EDGAR is the
event: the 8-K lands there first and the headlines follow. But filings as
published are hard to use as news:

- A filing's own description is usually just the form (`"8-K"`): no company,
  no ticker. Stored as-is, every relevance check would drop it and every dedup
  key would collide with every other company's 8-K.
- Most filings are routine insider paperwork, dozens a month.
- The `data.sec.gov` submissions payload is columnar: `filings.recent` is
  parallel lists rather than a list of filings, and nothing in it names the
  company except the top-level `name`. `recent` carries up to a thousand
  filings and most of them are form 4s.
- A company's own filings are only half its regulatory footprint. A customer's
  10-K naming it as a concentration risk is filed under the customer's CIK and
  shows up in no news feed; only full-text search (`efts.sec.gov`) finds it.

Access rules (contact address, rate limit) are in ADR-0005 and ADR-0007;
routing and lanes in ADR-0008.

## Decision

### Submissions feed (`fetch`, `parse_data`)

- **Look-up.** The ticker -> CIK map (`company_tickers.json`) is keyed by row
  index rather than by symbol (`SEC_TICKERS` fixture). The CIK is zero-padded
  to ten digits in the submissions URL, unpadded in the payload.
- **Bounded scan.** `_MAX_SCAN` (300) slices `recent`. It bounds how far back a
  first backfill reaches; anything older than this is history, not news.
- **Material forms only** (`_MATERIAL_FORMS`), matched as prefixes so
  amendments (`8-K/A`) and series (`424B5`) come along for free:
  - `8-K`: material event, the one that moves prices
  - `10-K`: annual report; `10-Q`: quarterly report
  - `6-K`: foreign private issuer interim report; `20-F`: foreign private
    issuer annual report; `40-F`: Canadian annual report
  - `425`: merger / business combination communication
  - `DEF 14A`: proxy statement; `DEFM14A`: merger proxy
  - `SC 13D`: activist stake; `SC TO`: tender offer
  - `S-1`: registration, IPO or new shares; `S-3`: shelf registration
  - `424B`: prospectus supplement, i.e. an actual raise
- **Insider forms are counted, never published** (`_INSIDER_FORMS`, prefixes
  again so `4/A` comes along with `4`). In
  `test_form_4s_are_counted_and_never_published` the 8-K is the only thing
  that reaches the feed.
- **Titles are constructed**: `"Apple Inc. filed 8-K: Current report"`. The
  filing's description is usually just the form again (`"8-K"`), which would
  title as `"Apple Inc. filed 8-K: 8-K"`, so it is dropped when it says
  nothing.
- **Timestamp from `acceptanceDateTime`.** That is what makes this a real-time
  source. `filingDate` is a date alone, so every filing that day would carry
  the same timestamp and sort arbitrarily. `filingDate` is only the fallback.

### Full-text search (`full_text`, `parse_full_text`, `_FULLTEXT_FORMS`)

- **The company name is quoted** (`q="Rocket Lab"`), so it matches as a
  phrase. Unquoted, "Rocket Lab" matches every filing containing "rocket" or
  "lab", which is the over-broad search that made GDELT unusable in this
  package.
- **Forms worth surfacing** (`_FULLTEXT_FORMS`: `10-K`, `10-Q`, `8-K`, `20-F`,
  `DEF 14A`). An annual or quarterly report naming another company is the
  concentration-risk case; a proxy or an 8-K naming one is usually a business
  relationship. Insider forms are excluded here too: a form 4 mentioning a
  company is its own filer's paperwork, not news about it.
- **Our own filings are skipped**: they are already in the feed via the
  submissions source.
- **`form`, not `file_type`.** `form` is the parent filing, `file_type` the
  individual document. A hit inside an exhibit reports `file_type`
  `"EX-99.1"`, which reads as nonsense in a headline; the thing that was filed
  is the 8-K. `file_type` is only the fallback.
- **The title names both companies** (`"{filer} names {company_name} in its
  {form}"`): the stock so the relevance filter keeps it, and the filer so the
  headline says who said it
  (`test_a_hit_naming_another_filer_is_attributed_to_the_right_stock`).

## Consequences

- Matching `_MATERIAL_FORMS` exactly instead of by prefix silently drops
  amendments and `424B*` raises.
- Publishing insider forms swamps the feed; dropping them loses the insider
  counts.
- Using `filingDate` alone makes same-day filings sort arbitrarily and loses
  the real-time ordering.
- Unquoting the full-text query brings back GDELT-style over-matching.
- Titling full-text hits by `file_type` gives headlines like "... in its
  EX-99.1"; titling them without the stock's name gets them dropped by the
  relevance filter.
- Using the description as the title when it repeats the form gives
  "filed 8-K: 8-K".

Gap noted while writing: the module docstring and the `SEC_SUBMISSIONS`
fixture name form 144 as routine insider paperwork, but `_INSIDER_FORMS` is
`("3", "4", "5", "13F")`. A 144 is therefore neither material nor counted.
