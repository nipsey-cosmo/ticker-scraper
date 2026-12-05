# ADR-0010: Dedup, relevance and source ranking

- Status: accepted
- Date: 2026-12-05
- Code: `backend/normalize.py` (`_TRACKING_PARAMS`, `_OUTLET_SUFFIX`, `_STOPWORDS`, `strip_outlet_suffix`, `title_key`, `_SOURCE_RANK`), `backend/services/dedup.py` (`_SIMILARITY_THRESHOLD`, `_RELATED_ALLOWED`, `_LEADS_WITH_TICKER`, `_SPAM_MARKERS`, `_CHURN_PATTERNS`, `is_relevant`, `prepare`, `_semantic_pass`), `frontend/src/hooks/useStockNews.ts` (`dedupeByUrl`), `frontend/src/pages/Home.tsx` (`shownUrls`), `frontend/src/types/stock.ts` (`Relevance`), tests in `backend/tests/test_dedup.py`, `backend/tests/test_news_parsers.py`, `frontend/src/hooks/useStockNews.test.ts`

## Context

The same story arrives many times: ten outlets rewrite one wire story, Google
News wraps links in redirects, and tracking parameters make one URL look like
several. Symbol-keyed sources also hand back items that are not about the stock
at all. On a quiet day, on-topic SEO filler ("churn") is most of the feed.

Two failures shaped the current rules:

- The previous version discarded all press releases as spam, which threw away a
  company's own earnings release, often the most important item of the day.
- Yahoo's search and RSS endpoints look symbol-keyed but silently fall back to
  generic market news when they have nothing for a ticker: asking for IVU.DE
  returned "Warsh-led Fed leaves rates on hold" and a Jersey Mike's IPO notice.

The bar for every filter is "only the unambiguous case". Over-broad matching is
what kills a dedup or relevance layer (see ADR-0004 for the same lesson on the
semantic threshold).

## Decision

### Normalising titles and URLs (`backend/normalize.py`)

- `_TRACKING_PARAMS`: tracking junk that makes the same article look like
  several is stripped from URLs.
- `_OUTLET_SUFFIX`: Google News appends " - Outlet"; plenty of feeds use
  " | Outlet". Both are stripped before comparing titles.
- `strip_outlet_suffix` never strips a title down to nothing: short headlines
  are all suffix-shaped, so if the result is shorter than 12 characters the
  original title is kept.
- `_STOPWORDS` holds words that carry no story identity. It deliberately
  excludes negations and finance verbs: "beats" vs "misses" is the whole story.

### Source ranking (`_SOURCE_RANK`)

When several outlets carry the same story, keep the most trustworthy copy.
Lower is better.

- The filing outranks everyone reporting on the filing (`sec.gov` is 0).
- The company's own release outranks everyone rewriting it (the wires,
  GlobeNewswire, Business Wire, PR Newswire, are 0).
- Aggregator republishes (`msn.com`, 5): the story is real, the attribution is
  second-hand.
- An unresolved Google redirect (`news.google.com`, 6) works but carries no
  attribution; `bing.com` (6) is the same, for the rare link that would not
  unwrap.

### Lexical and semantic dedup (`backend/services/dedup.py`)

- `_SIMILARITY_THRESHOLD` (88): two headlines are the same story if they share
  a normalised key (`title_key`), or read almost the same. `token_set_ratio`
  already ignores word order and padding, so the threshold can sit high
  without missing rewrites.
- `prepare` sorts candidates best copy first, so the first article to claim a
  cluster is its winner.
- If a story is already stored, keep the stored row and top it up rather than
  inserting another.
- `_semantic_pass` follows the same rules: clusters are in quality order, so
  the first copy of a story examined is the best one, the same rule the
  lexical passes elect winners by. A story that matches something already
  stored keeps the stored row and tops it up, exactly as the lexical
  already-stored path does. Only cluster winners are embedded: a test feeds
  three copies of one story plus one churn headline, and only the surviving
  winner may reach the embedder. The semantic threshold itself is ADR-0004.

### Relevance: does the article name the stock? (`is_relevant`, `_RELATED_ALLOWED`)

- Whole-word matching: "Apples are cheaper this autumn" must not match AAPL,
  and "A new application framework launched" must not match APP.
- A distinctive single-word name is enough on its own ("Nvidia", "Tesla").
- Articles that never name the stock are tagged `related` rather than
  `direct` (`Relevance` in `frontend/src/types/stock.ts`: 'direct' names the
  stock; 'related' is sector context from a curated feed). `_RELATED_ALLOWED`
  lists which sources may contribute such articles:
  - **Finviz**: its quote page is a genuinely hand-curated per-ticker table, so
    an unnamed item there is real sector context. "Space stocks are falling
    hard" matters to a Rocket Lab holder and is kept as `related`.
  - **Publisher sitemaps**: trusted for the same reason. An unnamed item only
    gets this far when the publisher's own editors tagged the article with
    this stock's symbol, and that tag is the curation. Nothing else about them
    is trusted: spam, churn and the other-company test still apply. The
    `tickers` set on the raw article never reaches a stored row; the match
    survives `prepare` only as `related`.
  - **Not Yahoo**: because of the generic-news fallback above, Yahoo search and
    RSS, like Google News, must name the stock to count.
- Even a curated table sometimes lists another company's story, so the
  other-company test runs on curated sources too.

### Other-company test (`_LEADS_WITH_TICKER`)

The dominant false positive from symbol-keyed sources is an article about a
different company entirely: Yahoo's news search for RKLB returned "IBRX Stock
Extends 5-Day Losing Streak". Such headlines lead with the other ticker, so a
headline that leads with a ticker followed by "stock", "shares", "earnings" or
a quarter is dropped.

The leading group is deliberately case-*sensitive*: tickers are written in
caps. With IGNORECASE it also matched ordinary capitalised words, so "Space
stocks are falling hard" and "Tesla shares rise" were read as other companies'
tickers and dropped.

### Spam (`_SPAM_MARKERS`)

Only unambiguous advertising (sponsored content, advertorial, paid post and
the like). Press releases are deliberately *not* filtered.

### Churn (`_CHURN_PATTERNS`)

Churn is unique, on-topic, zero-information SEO filler. It passes every other
filter: it names the stock, it isn't an ad, and each outlet's version is a
genuinely different article. Nothing before this catches it.

- Same philosophy as `_SPAM_MARKERS`: *only unambiguous churn*. Advice
  questions are churn: the headline *is* the question, so there is no news.
- Deliberately kept, because they carry information and the sentiment lexicon
  scores them: analyst actions (price targets, up/downgrades), which move
  prices; earnings coverage; press releases; event-reporting headlines ("Why
  Nvidia fell 5% today"). `TestChurn.test_real_news_survives` holds live
  headlines the broader patterns must not swallow.
- Apostrophes are a character class throughout: half these publishers emit the
  curly one.
- Several patterns are unanchored on purpose: the live feed puts the question
  at the end as often as the start ("NVIDIA Stock Price Up 2.9% - Should You
  Buy?"). The `.{1,60}?` gaps exist because publishers pad the subject out to
  "NVIDIA Corp (NVDA) Stock" rather than "Nvidia".

### Multilingual wire feeds

Business Wire's home feed carries every release in up to ten languages, they
all name the ticker, and token overlap cannot match Arabic to English. The
`WIRE_RSS` fixture in `backend/tests/test_news_parsers.py` (trimmed from live
pulls of all three wires) keeps an Arabic item as the trap.

### Frontend: dedup by URL, not id (`dedupeByUrl`, `shownUrls`)

`news` stores a row per (article, stock) pair, so a Yahoo piece naming both
Apple and Microsoft is two rows with two ids and two tickers. Every section
keys on id, which cannot see that. The real failure: Latest showed the
identical headline twice in a row, tagged MSFT +15.51% and AAPL -1.41%. The URL
is what actually identifies a story, so de-duplication in
`frontend/src/hooks/useStockNews.ts` (`dedupeByUrl`) uses it.
`frontend/src/pages/Home.tsx` (`shownUrls`) is keyed on URL for the same
reason: id-based matching lets the river repeat what Trending already led with.

## Consequences

- Adding negations or finance verbs to `_STOPWORDS` merges "beats" and "misses"
  stories into one.
- Letting `strip_outlet_suffix` return an empty or tiny string makes every
  short headline collide.
- Lowering `_SIMILARITY_THRESHOLD` because "it should catch more" merges
  distinct stories; `token_set_ratio` already handles reordering.
- Changing the order in `prepare` so candidates are not best-first lets a worse
  copy (an aggregator, a Google redirect) win the cluster.
- Adding Yahoo (or Google News) to `_RELATED_ALLOWED` lets generic market news
  into every ticker's feed.
- Adding `re.IGNORECASE` to `_LEADS_WITH_TICKER` drops genuine headlines that
  start with a capitalised word.
- Filtering press releases as spam, or broadening churn to analyst actions or
  earnings, removes the most important items of the day.
- Anchoring the churn patterns, or replacing the apostrophe class with `'`,
  lets most live churn through.
- Switching `dedupeByUrl` or `shownUrls` back to id brings back the same
  headline printed twice under different tickers.
