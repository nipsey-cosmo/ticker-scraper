# ADR-0017: Sentiment scoring and display

- Status: accepted
- Date: 2026-12-05
- Code: `backend/services/sentiment_service.py` (`FINANCE_LEXICON`, `PHRASE_LEXICON`, `NEUTRALISE`, `_FLEXIBLE_HEADS`, `_GAP`, `_PHRASE_PATTERN`, `_resolve_phrase`, `_finbert_scores`, `_TITLE_WEIGHT`), `frontend/src/lib/format.ts` (`formatSentiment`), `frontend/src/components/TickerTag.tsx`, `frontend/src/components/TrendingTickers.tsx` (`scored`), `frontend/src/components/graphs/UniverseCharts.tsx` (`DivergenceChart`), `frontend/src/components/graphs/theme.ts` (`SENTIMENT_SCALE`, `scoreColor`, `SENTIMENT_AXIS`), tests in `backend/tests/test_graphs.py`, `backend/tests/test_news_parsers.py`

## Context

Stock VADER is a general-purpose lexicon. It does not know market polarity, it
misses the direction words headlines use most ("Is Down 7.6%"), it reads hedges
as positive, and it splits on whitespace so multi-word phrases never match.
Feed descriptions are often syndication boilerplate. On screen, a sentiment
score sits next to a price move, and both have a sign.

## Decision

### Lexicon (`FINANCE_LEXICON`, `NEUTRALISE`)

- VADER's scale is roughly -4 … +4 per token. `FINANCE_LEXICON` holds the terms
  that decide a financial headline's direction, with the polarity they carry
  *in markets*.
- Direction words are added: they are absent from stock VADER, yet "Is Down
  7.6%" is the most common way a headline states the only fact that matters.
- Hedges that VADER reads as positive, but which only soften a claim ("could",
  "may", "might", "should"), are set to 0.0.
- `NEUTRALISE` lists words VADER scores but which carry no market direction, so
  they add only noise.

### Phrases (`PHRASE_LEXICON`, `_FLEXIBLE_HEADS`, `_GAP`, `_PHRASE_PATTERN`, `_resolve_phrase`)

- VADER splits on whitespace, so a multi-word lexicon entry never matches.
  Phrases are collapsed to a single token first (`_collapse_phrases`). That is
  the only way to score phrases that mean the opposite of their parts: "cuts
  dividend" is bad news built from a positive noun.
- `_FLEXIBLE_HEADS`: verb/noun pairs that routinely take a qualifier between
  them ("raises *earnings* guidance", "cuts its *full-year* guidance", "beats
  *analyst* estimates"). Matching only the contiguous phrase missed all of
  those, so these families tolerate intervening words. The rest stay strict,
  because loosening "short seller" or "profit taking" would invent signal.
- `_GAP` allows up to three intervening word tokens, not two: a hyphenated
  qualifier ("its full-year guidance") counts as three word tokens once the
  hyphen is treated as a separator. Note the two source comments disagree:
  the `_FLEXIBLE_HEADS` comment said "up to two intervening words", while the
  `_GAP` comment and the regex (`{0,3}`) say three. The code uses three.
- `_PHRASE_PATTERN` tries longest phrases first, so "cuts price target" wins
  over "price target".
- `_resolve_phrase`: when qualifiers were skipped, the first and last words
  carry the meaning.

### Weighting and backends (`_TITLE_WEIGHT`, `_finbert_scores`)

- `_TITLE_WEIGHT` (0.75): the headline states the fact; descriptions are often
  syndication boilerplate ("find out what this means for your portfolio"), so
  they get a light vote rather than an equal one. Scoring them equally flipped
  "Rocket Lab Is Down 7.6%" positive.
- Where an extracted article body exists, the scorer reads the article, not
  only the headline (`TestBodyBackfill.test_a_good_page_is_stored_and_read_by_the_scorer`).
- `_finbert_scores`: FinBERT's "neutral" is often just low confidence, so the
  tuned lexicon breaks the tie when it feels strongly.

### Buckets

A score above +0.2 is positive, below -0.2 is negative, and anything in
between, including exactly -0.2, is neutral
(`TestStockEndpoint.test_scores_land_in_the_right_bucket`: 0.4 and 0.6 are
positive, -0.2 is neutral).

### Display

- `formatSentiment` keeps the raw -1…1 scale rather than a percentage: the
  number appears beside a price move that *is* a percentage, and two
  differently meaning percentages side by side invite reading one as the other.
- `TickerTag` carries the stock's sentiment as well as its price move, so the
  score is readable where the ticker is mentioned, not only in the rail. It is
  the *stock's* average, not the article's: the chip labels the ticker, and a
  per-article score would show the same ticker three different numbers in one
  column. The article's own score lives in its detail dialog.
- `TrendingTickers` is scoped to the watchlist, because that is the only
  universe with stored quotes; calling it a market-wide leaderboard would be a
  lie the data cannot back. Sentiment is a different ranking of the same
  stocks, not a different set: a stock can be down on the day and still be the
  best-covered story, which is exactly the divergence worth seeing.
- `scored` in `TrendingTickers` is a separate filter from `priced`: a stock can
  have a quote and no scored coverage, or coverage and no quote.

### Colour (`frontend/src/components/graphs/theme.ts`)

- `scoreColor`: FT blue for constructive, claret for hostile. Green and red are
  reserved for price, where a sign really does mean money.
- `DivergenceChart` uses the sentiment palette, not the price one. Green and red
  would read as good and bad; divergence is neither, only "which side ran
  ahead", and blue-means-coverage matches the heatmap above it.
- `SENTIMENT_SCALE` is anchored at zero, not at the data's range, so a neutral
  week is the same colour on every chart and in every timeframe. A relative
  scale would repaint the whole heatmap when one stock has a bad Tuesday.
- `SENTIMENT_AXIS`: every sentiment chart shares the −1..+1 axis, so they stay
  comparable.

## Consequences

- Adding phrases to `FINANCE_LEXICON` as multi-word keys does nothing; they
  must go through `PHRASE_LEXICON` and the collapse step.
- Making every phrase flexible invents signal; shrinking `_GAP` to two misses
  hyphenated qualifiers.
- Reordering `_PHRASE_PATTERN` so shorter phrases match first scores "cuts
  price target" as "price target".
- Raising the description weight to equal the title flips clear headlines.
- Dropping the lexicon tie-break leaves FinBERT reporting low confidence as
  neutral.
- Reusing `priced` for the sentiment tables silently drops stocks with coverage
  but no quote.
- Using green/red for sentiment, or a data-relative colour scale or axis, makes
  charts disagree with each other and with the price colours.
