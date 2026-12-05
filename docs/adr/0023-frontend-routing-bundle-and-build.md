# ADR-0023: Frontend routing, bundle and build

- Status: accepted
- Date: 2026-12-05
- Code: `frontend/src/lib/router.ts` (`CHANGED`, `linkProps`), `frontend/src/lib/router.test.ts`, `frontend/src/App.tsx` (`App`, `Graphs`), `frontend/src/lib/plotly.ts` (`Plotly.register`), `frontend/src/types/plotly.d.ts` (`PlotlyStatic`), `frontend/vite.config.ts` (`define.global`, `optimizeDeps.include`, `build.target`), `frontend/scripts/serve-dist.mjs` (`COMPRESSIBLE`, `requested`, `Cache-Control`), `frontend/src/main.tsx` (react-grab dev import), `frontend/src/pages/Home.tsx` (`EditWatchlistDialog`), `frontend/src/components/ArticleDialog.tsx`, `frontend/src/components/EditWatchlistDialog.tsx`, `frontend/src/components/ComboBox.tsx`, `frontend/src/components/AiSettingsDialog.tsx` (`Row`), `frontend/src/components/WatchlistWheel.tsx`, `frontend/src/hooks/useToast.ts`

## Context

The front page is meant to paint fast: this app refuses to load a webfont
because it would block the first paint. The graphs page needs Plotly, which is
large, and it is the only page that does. There are two routes, `/` and
`/graphs`. Every dependency is weighed against what it costs in the bundle and
what the platform already provides.

## Decision

### Routing: the History API, no react-router (`lib/router.ts`)

Two routes, so: the History API and a `popstate` listener, which is all two
routes need. react-router would ship a matcher, a history abstraction and a
context tree to decide between "/" and "/graphs", more code than the whole
graphs page's routing needs. This is the platform feature it wraps.

- `popstate` only fires for back/forward, so pushes announce themselves
  (`CHANGED`).
- `linkProps` keeps a real `<a href>` in the markup so the link is
  middle-clickable, copyable and announced as a link; it only intercepts the
  plain left click that would otherwise reload the whole bundle. Ctrl/cmd-click
  opens a new tab, and hijacking it would break that, so modified clicks are
  left to the browser (`router.test.ts`).
- Both the dev server and `scripts/serve-dist.mjs` already fall back to
  `index.html` for unknown paths, so a hard reload on `/graphs` works without
  any further configuration.

### Code splitting: keep the front page small

- **Graphs** (`App.tsx` `Graphs`): behind a route, so Plotly and the seven
  charts stay out of the front page's bundle entirely. The graphs chunk is
  larger than everything else combined. `lib/plotly.ts` is only ever reached
  through that lazy import, so it lands in its own chunk and the home page
  never downloads it.
- **Dialogs** (`Home.tsx` `EditWatchlistDialog`, `ArticleDialog`): behind a
  click, so they stay out of the initial bundle entirely and cost nothing until
  a click.
- **Suspense fallback** (`App.tsx` `App`): no spinner. The fallback flashes for
  the length of one chunk fetch on localhost, and an empty paper-coloured
  screen reads better than a spinner that appears and vanishes.

### A custom Plotly build (`lib/plotly.ts`, `types/plotly.d.ts`)

`plotly.js-dist` is ~4.5MB of source for forty trace types: globes, ternary
plots, sankeys, mesh3d. In an app that refuses to load a webfont because it
would block the first paint, shipping that to draw seven charts is not a trade
worth making. `lib/plotly.ts` imports `plotly.js/lib/core` and registers four
trace modules (`bar`, `box`, `candlestick`, `heatmap`), roughly a tenth of the
full bundle. `core` already includes scatter, which is why it isn't
registered.

Types: `@types/plotly.js` describes `plotly.js-dist`, not `plotly.js/lib/core`
plus registrations, and pulling it in would type a bundle this app
deliberately does not ship. `PlotlyStatic` declares only the four calls
actually made. `data` and `layout` stay `unknown[]`/`object` because every
chart passes a different trace shape and a hand-written union would be wrong
within a week.

### Vite workarounds for Plotly in dev (`vite.config.ts`)

- **`define.global`**: one of Plotly's transitive dependencies reaches for
  Node's `global`. The production build shims it and works; esbuild's dev
  pre-bundle does not, so `/graphs` threw `global is not defined` and React
  unmounted the whole tree: a blank page in dev and a correct one in the build,
  which is a miserable thing to debug. `global` is defined as `globalThis` for
  both the build and the esbuild pre-bundle. Nothing in this app's own source
  uses `global`.
- **`optimizeDeps.include`**: Vite crawls static imports at startup to decide
  what to pre-bundle, and it cannot see into a lazily imported route. Left to
  discover these on the first request to `/graphs` it optimises them one at a
  time, stamping a different `?v=` on each and invalidating the ones already
  sent; the page then reload-loops and renders blank. Naming them here
  pre-bundles all five (`core` plus the four trace modules) in the startup
  pass.
- **`build.target`**: es2020. Every browser that supports the APIs this app
  uses (IntersectionObserver, dynamic import) is well past es2020, so don't
  ship transpiler output for engines that will never load it.

### Serving the built bundle (`scripts/serve-dist.mjs`)

`vite preview` sends everything uncompressed, so the built bundle could not be
measured, or scored, the way it would actually ship. Node's stdlib has both
codecs and an HTTP server, so this needs no dependency.

- `COMPRESSIBLE`: already-compressed formats gain nothing and cost CPU, so they
  are sent as is.
- **Path safety** (`requested`): `normalize()` collapses `..` before the prefix
  check, so a crafted path cannot escape `dist/`.
- **Cache-Control**: Vite fingerprints everything under `/assets/`, so it is
  immutable; the HTML entry point must never be cached or a deploy would not
  land.
- HTTP/2 and HTTP/3 are deliberately absent: both require a certificate, and
  Node cannot mint one from the standard library. Terminate them at whatever
  proxy or CDN fronts this in production; the compression and cache headers are
  the part that belongs in the app.

### Dev tooling: React Grab, dev only (`main.tsx`)

React Grab: hover an element, ⌘C, and the paste carries its source location
for an agent. Dev only, and the gate is what makes that true: Vite replaces
`import.meta.env.DEV` with a literal `false` in a build, so the dynamic import
is dead code the bundler drops entirely rather than a runtime check shipping a
386kB overlay to production. It is dynamic, and above the imports, because
that is what the package documents for Vite. Static imports hoist above this
block regardless, so it is the reading order that changes, not the execution
order.

### Few dependencies: use the platform or a few lines

- **No theme provider** (`App.tsx`): FT is one palette on paper, and a dark
  mode nobody asked for is a class toggle plus a second set of tokens to keep
  in sync.
- **No toast library** (`useToast`): the whole requirement is "say what just
  changed, then go away", which is a string and a timer. sonner/react-hot-toast
  would add a dependency and a portal to render a div this app already knows
  how to style.
- **Hand-rolled combobox** (`ComboBox`): rather than cmdk + popover. It is one
  input and one list, and the two libraries together cost more than the
  component does.
- **Radix straight, without the shadcn wrapper** (`EditWatchlistDialog`): the
  focus trap, the escape key and the aria wiring are worth a dependency; a
  `cn()` helper over two class-string libraries, for one dialog, is not.
- **Plain checkbox** (`AiSettingsDialog.tsx` `Row`): not a custom switch. It is
  keyboard-operable, announced correctly and styled by the platform for free;
  a div with `role="switch"` would be more code to arrive back where
  `<input type="checkbox">` starts.
- **SVG ring, not a charting library** (`WatchlistWheel`): same job as before,
  one segment per followed stock, click to edit, but drawn as a bare SVG ring.
  Recharts was ~100kB of the old critical path to render eleven equal arcs; a
  dasharray does it in a dozen lines and nothing else on the page needed the
  dependency.

## Consequences

- Swapping `lib/plotly.ts` for `plotly.js-dist` multiplies the graphs chunk
  about tenfold. Adding a new trace type means registering it in
  `lib/plotly.ts` and adding it to `optimizeDeps.include`.
- Adding `@types/plotly.js` types a bundle the app does not ship.
- Removing `define.global` gives a blank `/graphs` in dev only (`global is not
  defined`) while the build still works. Removing `optimizeDeps.include` makes
  `/graphs` reload-loop and render blank in dev.
- Statically importing the graphs page, `lib/plotly.ts` or the dialogs pulls
  them into the front page's bundle.
- Importing react-grab statically, or without the `import.meta.env.DEV` gate,
  ships a 386kB overlay to production.
- In `serve-dist.mjs`, doing the prefix check before `normalize()` lets a
  crafted path escape `dist/`; caching the HTML entry point means a deploy does
  not land.
- In `router.ts`, dropping the `CHANGED` announcement means pushes go unnoticed
  (`popstate` does not fire for them); intercepting modified clicks breaks
  ctrl/cmd-click into a new tab.
- Known limit (ponytail): `serve-dist.mjs` compresses on first request and
  caches in memory. Fine for a dist of a few dozen files; precompress at build
  time if it ever serves real load.
