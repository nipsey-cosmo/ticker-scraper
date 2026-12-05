# ADR-0014: Minor-unit currencies (pence, cents)

- Status: accepted
- Date: 2026-12-05
- Code: `backend/services/yahoo.py` (`_MINOR_UNIT_DIVISORS`, `normalise_currency`, `parse_chart`, `_corporate_actions`), `backend/services/prices.py` (`parse_cnbc_bars`), `frontend/src/lib/format.ts` (`formatPrice`), `frontend/src/types/stock.ts` (`currencyCode`), tests in `backend/tests/test_prices.py`, `backend/tests/test_stream.py`, `frontend/src/lib/format.test.ts`

## Context

For a few venues, quotes come back in the exchange's minor unit, not its
currency: the LSE quotes in pence, Johannesburg in cents, Tel Aviv in agorot.
Shown raw, a number next to a "£" is a hundred times too big. Sources also
mislabel it: CNBC's live record for TEVA.TA is in agorot, labelled as shekels.

The same company can also be quoted in dollars, pounds or euros depending on
which listing the backend resolved.

## Decision

### Convert to major units in the backend (`normalise_currency`, `_MINOR_UNIT_DIVISORS`)

- `_MINOR_UNIT_DIVISORS` gives each minor-unit code a divisor of 100: `GBp` and
  `GBX` (LSE pence → `GBP`), `ZAC` (Johannesburg cents → `ZAR`), `ILA` (Tel
  Aviv agorot → `ILS`). `normalise_currency` returns the major code and the
  divisor, and prices are divided so the number next to a "£" is actually
  pounds.
- An unknown currency code passes through untouched rather than being guessed.

### Only money is scaled (`parse_chart`, `_corporate_actions`, `parse_cnbc_bars`)

- Volume is a share count, not money. Dividing it by the minor-unit divisor
  would report a hundredth of the real turnover on every LSE line. This holds
  in `parse_chart` (Yahoo) and in `parse_cnbc_bars` (CNBC).
- A dividend is money, quoted in the same minor unit as the price, so an LSE
  payout arrives in pence and has to come down with everything else. In
  `_corporate_actions`, volume is the only field that must *not* be scaled.
- Percentage change must be unaffected by the unit conversion
  (`TestParseChart.test_an_lse_quote_is_converted_to_pounds_throughout`), and
  is stored as a percent in its own column: 0.5, not 0.005
  (`backend/tests/test_stream.py`).

### Display follows the data (`formatPrice`, `currencyCode`)

`currencyCode` is the currency the price is actually quoted in, not the
catalogue's guess. `formatPrice` uses it, because the backend has already
converted minor units (LSE pence) to major ones and the listing decides the
currency.

## Consequences

- Removing the volume exemption understates LSE turnover a hundredfold;
  removing dividends from the conversion overstates LSE payouts a hundredfold.
- Guessing a divisor for unknown codes can corrupt a whole market's prices;
  pass-through is the safe failure.
- Formatting with the catalogue's currency instead of `currencyCode` shows the
  wrong symbol whenever a different listing was resolved.
- Open question, not decided here: the live stream (`backend/services/stream.py`
  `_session`) skips every minor-unit line (divisor 100, e.g. SHEL.L), so those
  stocks stay on the poll. Whether the stream quotes them in pence or pounds
  was never verified, because London was shut at every probe. The fix is to
  probe SHEL.L after 08:00 UTC, compare against the chart's
  `regularMarketPrice`, then divide stream prices by the divisor in `_session`
  and lift the `minor_units.get(...) != 1.0` guard (still skipping symbols with
  no known divisor).
