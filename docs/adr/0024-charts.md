# ADR-0024: Charts

- Status: accepted
- Date: 2026-12-05
- Code: `frontend/src/pages/Graphs.tsx` (`Graphs`, `TickerStrip`),
  `frontend/src/components/graphs/Chart.tsx` (`Chart`, `label`),
  `frontend/src/components/graphs/StockCharts.tsx` (`markerSize`, `connectgaps`),
  `frontend/src/components/graphs/UniverseCharts.tsx` (`UniverseCharts`, `byLatestSentiment`, `SentimentHeatmap`, `CrossSectionChart`),
  `frontend/src/components/graphs/GraphCard.tsx` (`GraphCard`),
  `frontend/src/types/graphs.ts` (`BarSeries`, `articles`, `maShortWindow`, `returnFrom`, `dataThrough`),
  `frontend/src/components/graphs/StockCharts.test.tsx`

## Context

The graphs page draws seven Plotly charts from arrays the API has already
aligned to a bucket grid (see ADR-0020). Several forces shape how they are
drawn:

- **The grid runs to today; the data usually does not.** The timeframe grid
  always ends today, while the scraper's last run is usually earlier. A 7-day
  view of a database last filled a week ago has no prices and no articles at
  all. That used to be the shape most likely to throw inside a Plotly trace
  builder, where the failure is a blank page rather than an error anyone sees.
- **Most stored history is one observation per day.** Outside the last day or
  two there is one price per day stored, so a daily candle has open, high, low
  and close all the same number and every candle is a flat dash.
- **No share volume is stored**, so the panel under the candles cannot be volume.
- **A daily grid is mostly weekends**, so any line drawn over it has regular
  empty buckets.
- **Plotly's own behaviour**: it draws the first y entry at the bottom, does no
  label collision avoidance, attaches window listeners for `responsive`, renders
  SVG with no semantics, and `Plotly.react` diffs against what is on screen.

## Decision

### Page layout (`Graphs.tsx` `Graphs`)

Seven charts in two halves: four that interrogate one instrument, three that
put every followed instrument beside each other. The stock and timeframe
pickers drive both, except where a chart is inherently cross-sectional, in
which case filtering it to one stock would leave nothing to compare.

- The default symbol is set by an effect once the watchlist arrives. The
  watchlist arrives a beat after the first paint, so the default lands once
  rather than being pinned to whatever was first in an empty array.
- `TickerStrip` is the same strip as the front page, so the masthead and the
  quotes stay put when you switch tabs. The wheel and the AI button belong to
  the front page's state, so on this page they take you there rather than
  duplicating two dialogs and their hooks on a page about charts.
- A `dataThrough` footnote states the most recent day holding a price or an
  article. Without the date, the empty right-hand edge of every chart reads as
  a rendering fault.
- `GraphCard` is anchored so a chart can be linked to directly: seven charts is
  more than fits on a screen, and "look at 05" should be a URL.

### Universe charts show the whole watchlist (`UniverseCharts.tsx`)

These deliberately show the whole watchlist rather than the selected stock.
They exist to put one holding in the context of the others, which a per-stock
filter would destroy.

### Data shapes the charts rely on (`types/graphs.ts`)

- `BarSeries`: the candles have their own, coarser grid, separate from the page
  grid, because a candle needs a range to draw and a daily candle here has none
  (see Context).
- `articles`: the lower panel is articles published, not share volume. None is
  stored.
- `maShortWindow` (and the long window): averaging windows in buckets, so the
  legend can name them accurately. The moving-average label is built from
  `maShortWindow` and `bucket`, not hardcoded: a "3-day average" on a monthly
  grid would be a lie.
- `returnFrom`: the days `periodReturn` actually spans, which is often narrower
  than the timeframe.
- `dataThrough`: most recent day holding a price or an article. The grid runs
  to today.

### Encodings (`StockCharts.tsx`, `UniverseCharts.tsx`)

- `markerSize`: bubble *area*, not diameter, tracks the article count. Doubling
  the radius would quadruple the ink for twice the articles and overstate a
  busy week.
- `connectgaps` on the moving averages: connected across empty buckets, unlike
  the close line. A moving average is a statistic over sessions, and a daily
  grid is mostly weekends; leaving the gaps open shatters the line into
  two-point fragments and the longer window disappears entirely. The close line
  underneath still shows honestly where there was no price.
- `connectgaps` on drawdown: also connected. Drawdown is a running measure
  against the peak, and it does not reset over a weekend.
- `byLatestSentiment`: rows read top-down from most to least positive, so the
  current leaders are the first thing the eye lands on. Plotly draws the first
  y entry at the bottom, hence the reversal.
- `SentimentHeatmap`: nulls fall through to the paper behind, which is what
  marks a bucket with no coverage. A cell shaded neutral would claim a reading.
- `SentimentHeatmap` click handling: no Plotly click event. It would be a
  second listener and a second teardown; the axis label already carries the
  ticker.
- `CrossSectionChart`: points are sorted by return so neighbouring points are
  adjacent in the array, which is what makes alternating the label above and
  below the marker actually separate them. Plotly does no collision avoidance
  of its own.

### The Plotly wrapper (`Chart.tsx` `Chart`)

- Updates go through `Plotly.react`, which diffs against what is already on
  screen rather than tearing the plot down, so switching timeframe animates the
  axes instead of flashing an empty box.
- The purge is in its own effect with an empty dependency list. Running it on
  every data change would defeat `Plotly.react`. It must still run on unmount:
  Plotly attaches window listeners for `responsive`, so an unmounted chart that
  was never purged keeps the whole figure alive on every resize.
- Callers must memoise `data` and `layout`; they are compared by reference.
- `label` is announced in place of the drawing. Plotly renders SVG with no
  semantics.

## Consequences

- **Empty windows are the normal case, not an edge case.** `StockCharts.test.tsx`
  keeps an `emptyStock` fixture that is what the API really returns for a window
  that ends after the last scrape. Removing the empty-branch short-circuits or
  that test brings back the blank page.
- Drawing daily candles from the page grid gives a row of flat dashes; keep
  `BarSeries` on its own coarser grid.
- Relabelling the lower panel "volume" would be false; there is no volume data.
- Hardcoding a moving-average label ("3-day") is wrong on any grid but daily.
- Switching marker size to diameter overstates busy weeks fourfold.
- Turning `connectgaps` off on the moving averages or drawdown breaks the lines
  into fragments over weekends; turning it on for the close line would hide
  missing prices.
- Dropping the reversal in `byLatestSentiment` puts the leaders at the bottom.
- Filling heatmap nulls with a neutral colour claims a reading that does not
  exist.
- Unsorting the cross-section data makes the alternating labels collide.
- Adding a Plotly click handler to the heatmap means another listener to tear
  down.
- In `Chart`, moving the purge into the data effect kills the animated update;
  removing it leaks every figure through its resize listener; passing
  un-memoised `data` or `layout` re-renders every time.
- Filtering the universe charts to the selected stock removes the only thing
  they show.
