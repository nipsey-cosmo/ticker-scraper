# ADR-0026: Accessibility and UI components

- Status: accepted
- Date: 2026-12-05
- Code: `frontend/src/components/Toast.tsx` (`Toast`),
  `frontend/src/hooks/useToast.ts` (`useToast`),
  `frontend/src/pages/Home.tsx` (`changeAiSetting`, Toast rendering),
  `frontend/src/components/AiSettingsDialog.tsx` (`AiSettingsDialogProps`, `AiSettingsDialog`),
  `frontend/src/components/ArticleDialog.tsx` (`ArticleDialog`, `stored`),
  `frontend/src/components/Headline.tsx` (`Headline`),
  `frontend/src/components/ComboBox.tsx` (`ComboBox`),
  `frontend/src/components/SearchBar.tsx` (`SearchBar`),
  `frontend/src/components/TickerTag.tsx` (`TickerTag`),
  `frontend/src/components/WatchlistWheel.tsx` (`WatchlistWheel`),
  `frontend/src/components/Masthead.tsx` (`Masthead`),
  `frontend/src/components/graphs/Chart.tsx` (`label`),
  tests: `Toast.test.tsx`, `AiSettingsToast.test.tsx`, `ArticleDialog.test.tsx`,
  `ComboBox.test.tsx`, `SearchBar.test.tsx`, `frontend/src/services/configApi.test.ts`

## Context

- A modal Radix dialog puts `aria-hidden="true"` on every other body child.
  That silently neuters an `aria-live` region sitting out there: the toast
  still appears, and a screen reader never hears it.
- Accessible names that replace visible text (an `aria-label` that does not
  contain what is on screen) are the mismatch screen-reader and voice-control
  users trip over when they speak what they see.
- `aria-label` on a bare `<span>` is not reliably announced.
- Plotly renders SVG with no semantics.
- A search input's native clear button empties the field but fires no Enter.

## Decision

### Toasts (`Toast.tsx`, `useToast.ts`, `Home.tsx`, `AiSettingsDialog.tsx`)

- `Toast` is `role="status"` with `aria-live="polite"`, so the change is
  announced without stealing focus. It always follows a deliberate click, so
  interrupting the user to tell them what they just did would be rude to a
  screen reader too.
- `useToast`: a second call replaces the first rather than stacking. Toggling
  twice quickly should leave the latest state on screen, not a pile to read in
  order. The first message's timer must not cut the second one short.
- `changeAiSetting`: the toast reports what the server confirmed, not what was
  clicked. A write that failed must not announce a change that did not happen.
  It also describes only the flag that changed: if both flags are off in the
  result but only summaries was touched, the toast is about summaries.
- Because of the Radix `aria-hidden` (see Context), while the settings dialog
  is open it renders the toast itself, as a sibling of the dialog content still
  inside the portal, so the live region escapes the `aria-hidden` applied to the
  rest of the page. The toggles that raise the toast live in the dialog, so the
  announcement has to live there too.
- The message state lives in `Home` either way, so it survives the handover.
  Rendering the toast in `Home` as well while the dialog is open would
  duplicate the message; rendering it only in the dialog would drop it the
  moment the dialog closes.

### Article dialog and headlines (`ArticleDialog.tsx`, `Headline.tsx`)

- The dialog replaced the headline's outbound link, so it must always offer a
  way out to the original source; if that goes missing the article becomes
  unreachable rather than merely unstyled.
- When nothing was published with the article, the dialog says so plainly.
  91% of stored articles land here, so this is the common case, not an edge.
- Radix wants a description for the dialog's accessible name; when there is no
  text it stays visually hidden rather than rendering an empty paragraph.
- `stored`: prefer whatever the article already carries; the mutation result
  is only ever an addition to it, never a replacement.
- `Headline` is deliberately only the text, so callers keep wrapping it in
  their own heading element: `<h3><Headline/></h3>`. A button cannot legally
  contain a heading, and inverting that nesting would strip the document
  outline the sections rely on. The outbound link lives in the dialog rather
  than on the headline.

### ComboBox (`ComboBox.tsx`)

- Deliberately dumb: the caller owns the query string and supplies the
  options, so the same component backs both a client-side filter over the
  watchlist and a debounced server search over the whole catalogue. Only the
  popup mechanics (highlight, wrap, Escape, click-away, and the aria wiring that
  makes a listbox announce itself) live here.
- Click-away is handled explicitly, not by blur: blur alone would fire before
  the option's click handler.
- It clears its own text after a selection. Otherwise the box still reads
  "nvd" next to a chosen ticker, which looks like a pending search that never
  ran.

### Search bar (`SearchBar.tsx`)

- The text box searches *news* and nothing else. It used to double as a ticker
  jump, which made Enter ambiguous: the same keystroke either searched or
  navigated depending on an invisible highlight. Choosing a ticker is now its
  own control, and searching a ticker's name still finds that ticker's stories
  because the query matches the symbol column too. Because they are separate
  controls, searching leaves the ticker filter alone: "NVDA + launch" is a
  legitimate combination rather than two settings fighting each other.
- The ticker picker is a searchable dropdown that searches within the followed
  tickers: a long watchlist must not become an unscannable list.
- The query is committed on change-to-empty, because the native clear button
  fires no Enter; without this the results would stay up with nothing in the
  box.
- Clearing the sector sets it back to `null`, not `''`. An empty string would
  be sent to the API as a sector named "", which matches nothing.
- The ticker control is wrapped in a `div`, not a `label`. `<button>` is
  labelable, so wrapping the chip in a `<label>` would rename it "Ticker" and
  throw away the ticker and the clear hint its own content provides. The
  ComboBox carries its own `aria-label`, so nothing here needs the association.

### Accessible names extend visible text (`TickerTag.tsx`, `WatchlistWheel.tsx`)

- `TickerTag` extends the accessible name instead of replacing it. An
  `aria-label` of "Filter the feed to AAPL" would not contain the button's
  visible text, which is exactly the mismatch screen-reader users trip over
  when they speak what they see.
- `TickerTag`'s coloured dot is decorative: the signed number beside it already
  carries the direction, so colour is never the only channel.
- `WatchlistWheel` builds its accessible name from the visible text plus extra
  text, rather than replacing it with an `aria-label`. An `aria-label` would not
  contain the "12" and "Edit" a sighted user reads aloud to a screen-reader
  user, which is the mismatch the rule exists to catch.

### Text alternatives (`Masthead.tsx`, `graphs/Chart.tsx`)

- `Masthead` carries the real title in an sr-only element for assistive tech.
  Every letter of the visible title is a hidden per-letter span, and
  `aria-label` on a bare span is not reliably announced; without this the
  masthead would read as empty.
- `Chart` `label` is announced in place of the drawing, because Plotly renders
  SVG with no semantics.

## Consequences

- Moving the toast back outside the dialog's portal, or rendering it only in
  `Home`, makes it silent to screen readers while the dialog is open. Rendering
  it in both places duplicates it; only in the dialog drops it on close. The
  `AiSettingsToast.test.tsx` harness is wired the way `Home` wires it to catch
  this.
- Announcing the clicked state instead of the server's answer reports changes
  that failed. Stacking toasts, or letting the first timer clear the second,
  leaves stale or truncated messages.
- Removing the source link from `ArticleDialog` makes articles unreachable.
  Putting a button around a heading in `Headline` is invalid HTML and breaks the
  outline.
- Closing the ComboBox on blur swallows option clicks.
- Making the search box navigate again brings back the ambiguous Enter. Not
  committing on empty leaves results up with an empty box. Sending `''` for
  sector matches nothing.
- Wrapping the SearchBar ticker chip in a `<label>` renames the button to
  "Ticker". Replacing visible text with an `aria-label` on `TickerTag` or
  `WatchlistWheel` breaks label-in-name.
- Dropping the sr-only masthead title or the chart `label` leaves those
  elements empty to assistive tech.
