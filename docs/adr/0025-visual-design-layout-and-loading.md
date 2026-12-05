# ADR-0025: Visual design, layout and loading

- Status: accepted
- Date: 2026-12-05
- Code: `frontend/tailwind.config.ts` (theme, `serif`, `up`, `colors.border`),
  `frontend/src/components/graphs/theme.ts`,
  `frontend/src/components/graphs/GraphCard.tsx` (`GraphCard`, `title`),
  `frontend/src/lib/format.ts` (`changeClass`),
  `frontend/src/pages/Home.tsx` (feed grid, right rail, `change`),
  `frontend/src/components/FilterBar.tsx` (`FilterBar`),
  `frontend/src/components/LatestNews.tsx` (`LatestNews`),
  `frontend/src/components/TrendingNews.tsx` (`TrendingNews`, `leadIndex`, `featured`),
  `frontend/src/components/TrendingTickers.tsx` (`TrendingTickers`),
  `frontend/src/components/PinnedTickers.tsx` (`PinnedTickers`, `bySymbol`),
  `frontend/src/components/TickerStrip.tsx` (`TickerStrip`, `duration`),
  `frontend/src/components/WatchlistWheel.tsx` (`WatchlistWheel`, `SEGMENT_COLORS`),
  `frontend/src/components/NewsImage.tsx` (`NewsImage`, `priority`),
  `frontend/src/components/Masthead.tsx` (`Masthead`, `timings`, `delay`),
  `frontend/src/components/Masthead.test.tsx`

## Context

The app is styled after the FT: warm paper, rules rather than shadows, serif
headlines. The page layout follows Yahoo's three-column masthead. The
reference dashboard for the graphs was blue-on-white with an orange accent and
16px rounded cards.

Loading is dominated by things we do not control. Article images are
third-party URLs, so we cannot re-encode them to AVIF/WebP or offer a
`srcset`. Barely 5% of stored articles carry an image: most sources publish
through a Google redirect with no `og:image` behind it.

## Decision

### FT theme (`tailwind.config.ts`, `graphs/theme.ts`)

- Flat by construction: no radius scale, no shadow scale, no gradients. If a
  component wants elevation it has to reach outside the theme to get it, which
  is the point: FT separates things with rules, not shadows.
- `serif`: zero webfont bytes. FT's Financier/Metric are licensed, and the
  nearest system stacks cost nothing and render on the first paint.
- `colors.border` and the other shadcn tokens: the shadcn/radix primitives are
  remapped onto the FT palette so the dialog inherits it instead of carrying the
  old dark theme around.
- `graphs/theme.ts`: the same chart grammar as the reference dashboard (the
  trace types, the axis pairings, the two-panel splits), repainted onto
  Stocky's tokens: warm paper, ftblue against claret, hairline rules instead of
  shadows, and no corner radius anywhere. Values are duplicated from
  `tailwind.config.ts` because Plotly takes colours as strings, not classes.
- `GraphCard`: FT section grammar rather than the reference deck's cards: a
  heavy rule above the label and nothing below it, a serif headline. No border
  box, no radius, no shadow; the rules do the separating. `title` states what
  is plotted, plainly. No interpretation: the chart is the argument.
- `WatchlistWheel` `SEGMENT_COLORS`: segments read as a set, not a scale, so the
  ramp only has to stay legible on FT paper; hence muted editorial tones rather
  than a categorical palette.

### Colour contrast and direction (`tailwind.config.ts` `up`, `format.ts` `changeClass`)

- Up/down colours are checked against paper (`#FFF1E5`) *and* paper-tint
  (`#F2E5DA`), at the 11px the ticker chips use. `#00875A` only reached 4.11:1
  on paper, so the green is darkened to clear 4.5:1 on the tint too.
- `changeClass` gives the up/down colour, but the sign is always printed too,
  so colour is never the only channel carrying the direction (see also
  ADR-0026 on `TickerTag`).

### Front-page grid (`Home.tsx`)

- Yahoo's three-column masthead: Trending leads, Latest runs down the middle
  beside it, tickers sit on the right rail, and the river picks up underneath
  across the first two.
- The third column only appears at 1400px. Splitting three ways at the `xl`
  1280 breakpoint leaves the lead under 560px, which is too narrow for the
  hero's headline-beside-image split: it stacks and the section gets taller
  than the two-column version it replaced. Below 1400 the page stays as it was:
  Latest under Trending, tickers on the right.
- Placement is explicit rather than by source order, because the two layouts
  disagree about where Latest and the river belong.
- The right rail spans every row so it can stay pinned the whole way down. As
  a single-row item it was only as tall as Trending, and `sticky` stops at the
  bottom of its containing block, so it unpinned at the first divider and
  scrolled away with the page.
- `TrendingTickers` is not sticky itself: Home pins the whole rail, so the
  pinned-ticker panel above it stays on screen too.
- `LatestNews` carries no top margin of its own: above 1400px it is the middle
  column and has to line up with Trending's rule, so the page grid owns the
  spacing. Its headlines are sized for that ~280px column, not the full width.
  It is straight recency with no images: the counterweight to Trending's
  ranking, and the cheapest section on the page to render.
- `change`: any filter change is a fresh reading position, not a scroll
  continuation.

### Filter bar (`FilterBar.tsx`)

Shared so the tabs sit in the same place on both pages and neither needs a
back link: the way out is always the tab you are not on. The tab block is
320px, right-aligned inside the same max-width and padding the pages use, so
the tabs sit centred over the right-hand rail (the Pinned tickers column on the
front page). It is sized from the bar rather than from whatever the controls
left over, which differs per page and used to make the tabs jump as you
switched.

### Trending lead and images (`TrendingNews.tsx`, `NewsImage.tsx`)

- FT's lead: text and art side by side on a tinted panel, rather than Yahoo's
  stacked hero. A full-width 16:9 image at this column width pushes everything
  else below the fold.
- `leadIndex`: lead with art when the ranked set has any. With barely 5% of
  articles carrying an image, taking `articles[0]` unconditionally leaves the
  page's biggest slot empty most of the time. The lead is still one of the top
  movers' stories; only which of them gets the hero changes.
- `featured`: only promote a story to a picture card if it has a picture. An
  imageless "featured" card is indistinguishable from a list row, which reads
  as a broken grid rather than a hierarchy.
- The first headline is the LCP element, so its image is the one request on
  the page marked high priority (`NewsImage` `priority`; exactly one image on
  the page should set it) and everything below it is lazy.
- The second image beside the lead is also eager. The lead's image shares its
  row with the headline, so it is only half the panel wide; the other renders
  at a similar size and can win the LCP outright. Both are above the fold;
  leaving it lazy just means the LCP image is discovered late.
- `NewsImage`: the only levers on our side are loading priority,
  off-main-thread decoding, and a reserved box so a late image cannot shift
  the layout. A dead link renders as absent rather than as a broken icon.
  - React 18 has no `fetchPriority` prop; the lowercase `fetchpriority`
    attribute passes through.
  - No referrer is sent. Publisher CDNs commonly reject hotlinks by Referer,
    and we owe them no referrer anyway.

### Ticker strip marquee (`TickerStrip.tsx`, `WatchlistWheel.tsx`)

- The marquee is one CSS animation over a doubled list: no scroll listener, no
  timer, no per-frame React state. The old version ticked a `setInterval` every
  30ms and re-rendered the whole strip to move it one pixel; this runs on the
  compositor and stops entirely under `prefers-reduced-motion`.
- The list is doubled so the -50% wrap is seamless. The clone is decorative.
- `duration` is long enough per lap that a long watchlist doesn't sprint past.
- The `WatchlistWheel` button is `h-full` so the hit area fills the strip
  rather than the 36px ring, and `z-10` because the marquee beside it is
  translated left by half its own (very wide) width: its box passes under the
  button even though `overflow-hidden` clips what you see, which reads as an
  obscured target.

### Pinned tickers (`PinnedTickers.tsx`)

- Searches the whole catalogue, not just the watchlist, so a ticker can be
  watched without following it. The point is a temporary look, not a change to
  what gets scraped. Nothing is persisted: pins last as long as the page does,
  which is what "temporary" means and why there is no API for it.
- Quotes come from `/stocks/quotes`, which serves whatever is stored. A ticker
  nobody follows has never been scraped, so it can legitimately come back with
  no price. That shows as a dash rather than being hidden, or pinning would
  look broken instead of empty.
- `bySymbol`: render from `pinned` rather than from `quotes`, so a symbol
  appears the instant it is pinned instead of after the request lands.

### Masthead grading indicator (`Masthead.tsx`)

- Flickering RGB while the scraper is grading with the LLM, flat black when it
  is not: an ambient read on whether the app is spending tokens, without a
  status line taking up masthead space.
- Driven by the *effective* state, not the toggle: with the flag on but no
  usable key nothing is being graded, and a flickering title would be claiming
  otherwise.
- The randomness is per-letter timing, picked once at mount and then left to
  CSS (`.animate-rgb-flicker` in `index.css`). Re-rolling colours from JS on a
  timer would re-render the top of the page several times a second forever.
- `timings` are fixed for the life of the component: new offsets on every
  render would restart each letter's animation and the flicker would freeze.
- `delay` is negative, so each letter starts mid-cycle and they are already out
  of phase on the first frame rather than flashing in unison once.
- Black is the off state and also the base the animation paints over, so
  `prefers-reduced-motion` lands on a legible masthead rather than whichever
  colour the keyframes happened to start on.
- The space in the title is non-breaking so it never wraps mid-word in a
  cramped masthead.

## Consequences

- Adding radius, shadow or gradient scales to the theme invites elevation the
  design deliberately does not have. Adding a webfont costs first-paint bytes.
- Changing a colour in `tailwind.config.ts` without `graphs/theme.ts` (or vice
  versa) splits the palette; they are duplicated on purpose.
- Lightening the up green back toward `#00875A` fails 4.5:1 at 11px. Dropping
  the printed sign makes colour the only channel for direction.
- Moving the three-column split down to the `xl` 1280 breakpoint makes the hero
  stack and grow. Reverting to source-order placement breaks one of the two
  layouts. Making the rail single-row, or making `TrendingTickers` sticky on its
  own, unpins the rail at the first divider or leaves the pinned panel behind.
- Sizing the `FilterBar` tabs from leftover space makes them jump between pages.
- Taking `articles[0]` as the lead leaves the hero imageless most of the time.
  Making the second above-the-fold image lazy delays LCP discovery. Marking
  more than one image `priority`, or using a camelCase `fetchPriority` prop on
  React 18, loses the hint. Sending a Referer gets images refused by publisher
  CDNs.
- Driving the marquee from JS timers re-renders the strip every 30ms. Undoubling
  the list breaks the seamless wrap. Removing `h-full`/`z-10` from the wheel
  button puts its hit area under the translated marquee.
- Persisting pins turns a temporary look into state nobody asked for. Hiding
  unpriced pins makes pinning look broken. Rendering from `quotes` delays a new
  pin until the request lands.
- In the masthead: driving it from the toggle instead of the effective state
  claims grading that is not happening; re-rolling timings per render freezes
  the flicker; a positive or zero delay flashes all letters in unison; a
  non-black base colour leaves reduced-motion users on an arbitrary colour.
  `Masthead.test.tsx` checks that the two states are distinguishable from the
  DOM, that each letter has its own randomised timing, that the off state has
  no animation variables at all (not just an unused animation), that black
  sits underneath the animation, and that the title still reads as
  "Stock Pulse" to assistive tech: it is split into per-letter spans, so
  without the sr-only copy it would be empty (see ADR-0026).
