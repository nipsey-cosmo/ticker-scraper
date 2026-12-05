# Comment audit, first pass (2026-12-05)

Policy: [ADR-0001](adr/0001-comment-policy.md). Nothing has been deleted yet: this is the worklist for `/delete-comment`.

Line numbers are as of commit `4149a33`. Re-check a verdict against the code before acting on it.

## Progress

- [x] All 7 Stale comments deleted
- [x] `backend/settings.py`: ADR-0002 to ADR-0006 written, 6 pointers left; setting units moved to the `backend/README.md` table
- [x] Every other file: ADR-0007 to ADR-0027 written. 1,863 comment lines are now 174 `WORKAROUND` pointers plus 1 kept comment (`frontend/src/services/api.ts`, the empty `catch` that ESLint's `no-empty` needs)
- [ ] Issue to file: verify stream price units for minor-unit (pence) lines and lift the `divisor != 1` guard (`backend/services/stream.py` `_session`; see ADR-0013)

## Summary

| Category | Blocks | Lines | Action |
|---|---:|---:|---|
| Tautology | 263 | 299 | Delete |
| Stale | 7 | 14 | Delete |
| Excuse | 1 | 5 | Delete + issue |
| Decision | 644 | 1545 | Move to ADR |
| **Total** | **915** | **1863** | |

- 206 Decision blocks are **load-bearing** and keep a one-line `WORKAROUND: see ADR-NNNN` pointer.
- Estimated result once every file is done: 1863 comment lines become 206 pointer lines, so about 1657 lines leave the code (of ~26.3k). The Decision text is not lost: it moves into `docs/adr/`. Deletions alone (Tautology + Stale + Excuse): 318 lines.
- Not counted: docstrings, and comments in `pyproject.toml` and other non-code files.

## Stale (fix first: these mislead today)

- `backend/scheduler.py:62`: US close is 20:00 UTC in summer, not 21:30
- `frontend/src/components/TrendingNews.tsx:56`: Changelog of removed bug, describes old code
- `frontend/src/components/graphs/theme.ts:68`: Says axes replace, but code merges xaxis/yaxis with AXIS
- `frontend/src/config/api.ts:11`: Quotes now refresh every minute server-side, not hourly
- `frontend/src/hooks/useSectors.ts:9`: Claims long stale time but uses STALE_TIME.search (30s, shortest)
- `frontend/src/hooks/useStockNews.ts:109`: River now starts at offset 0, not LATEST_FETCH
- `frontend/vite.config.ts:44`: Now two routes and several lazy chunks, not one

## Excuse (issue drafts)

- `backend/services/stream.py:146`: **Verify stream price units for minor-unit (pence) lines and lift the divisor!=1 guard**. Unverified guard with explicit upgrade path; a TODO.

"ponytail:" notes (a known limit with an upgrade path) were mostly rated Decision. Only the stream.py one, an unverified assumption, was rated Excuse.

## Possible code bugs found while reviewing

- `frontend/src/components/SearchBar.tsx`: the industry options are indented with plain spaces, and browsers strip leading spaces in `<option>`, so the indent the comment describes probably never shows.

## Files by comment lines

| File | Lines | Taut. | Stale | Excuse | Decision | Load-bearing |
|---|---:|---:|---:|---:|---:|---:|
| `backend/settings.py` | 72 | 8 | 0 | 0 | 64 | 6 |
| `backend/services/dedup.py` | 59 | 9 | 0 | 0 | 50 | 8 |
| `frontend/src/hooks/useStockNews.ts` | 59 | 7 | 2 | 0 | 50 | 8 |
| `backend/services/http_client.py` | 55 | 7 | 0 | 0 | 48 | 7 |
| `backend/tests/test_prices.py` | 51 | 19 | 0 | 0 | 32 | 0 |
| `backend/services/prices.py` | 49 | 3 | 0 | 0 | 46 | 10 |
| `backend/services/events.py` | 45 | 3 | 0 | 0 | 42 | 6 |
| `backend/services/news/__init__.py` | 42 | 0 | 0 | 0 | 42 | 8 |
| `backend/services/news/sec_edgar.py` | 39 | 1 | 0 | 0 | 38 | 5 |
| `backend/services/symbols.py` | 39 | 7 | 0 | 0 | 32 | 6 |
| `backend/services/yahoo.py` | 39 | 4 | 0 | 0 | 35 | 9 |
| `backend/routes/schemas.py` | 34 | 6 | 0 | 0 | 28 | 1 |
| `frontend/src/pages/Home.tsx` | 34 | 0 | 0 | 0 | 34 | 5 |
| `backend/normalize.py` | 33 | 13 | 0 | 0 | 20 | 4 |
| `backend/services/sentiment_service.py` | 33 | 8 | 0 | 0 | 25 | 8 |
| `backend/tests/test_stream.py` | 33 | 10 | 0 | 0 | 23 | 0 |
| `backend/services/stream.py` | 30 | 4 | 0 | 5 | 21 | 7 |
| `backend/services/ai_service.py` | 29 | 3 | 0 | 0 | 26 | 5 |
| `frontend/src/components/TrendingNews.tsx` | 29 | 2 | 3 | 0 | 24 | 2 |
| `backend/build_catalogue.py` | 27 | 0 | 0 | 0 | 27 | 5 |
| `backend/db/news.py` | 25 | 3 | 0 | 0 | 22 | 5 |
| `backend/scheduler.py` | 25 | 0 | 1 | 0 | 24 | 2 |
| `frontend/src/components/NewsRiver.tsx` | 25 | 2 | 0 | 0 | 23 | 3 |
| `backend/routes/graphs.py` | 24 | 5 | 0 | 0 | 19 | 1 |
| `backend/routes/ws.py` | 24 | 1 | 0 | 0 | 23 | 4 |
| `backend/tests/test_dedup.py` | 23 | 13 | 0 | 0 | 10 | 0 |
| `frontend/src/components/Masthead.tsx` | 23 | 2 | 0 | 0 | 21 | 5 |
| `frontend/src/types/graphs.ts` | 23 | 8 | 0 | 0 | 15 | 1 |
| `backend/tests/test_http_client.py` | 22 | 12 | 0 | 0 | 10 | 1 |
| `frontend/src/components/SearchBar.tsx` | 22 | 2 | 0 | 0 | 20 | 4 |
| `frontend/tailwind.config.ts` | 22 | 12 | 0 | 0 | 10 | 1 |
| `frontend/src/lib/format.ts` | 21 | 7 | 0 | 0 | 14 | 1 |
| `backend/jobs.py` | 18 | 2 | 0 | 0 | 16 | 2 |
| `frontend/src/components/graphs/UniverseCharts.tsx` | 18 | 2 | 0 | 0 | 16 | 3 |
| `frontend/src/types/stock.ts` | 18 | 3 | 0 | 0 | 15 | 1 |
| `frontend/vite.config.ts` | 18 | 0 | 3 | 0 | 15 | 3 |
| `backend/db/connection.py` | 17 | 1 | 0 | 0 | 16 | 4 |
| `frontend/scripts/serve-dist.mjs` | 17 | 3 | 0 | 0 | 14 | 2 |
| `frontend/src/components/graphs/theme.ts` | 17 | 4 | 1 | 0 | 12 | 0 |
| `backend/services/news/sitemaps.py` | 16 | 1 | 0 | 0 | 15 | 3 |
| `backend/tests/test_news_sources.py` | 16 | 1 | 0 | 0 | 15 | 0 |
| `frontend/src/components/AiSettingsDialog.tsx` | 16 | 2 | 0 | 0 | 14 | 2 |
| `backend/tests/test_api.py` | 15 | 4 | 0 | 0 | 11 | 0 |
| `backend/tests/test_news_parsers.py` | 15 | 2 | 0 | 0 | 13 | 0 |
| `frontend/src/components/WatchlistWheel.tsx` | 15 | 1 | 0 | 0 | 14 | 2 |
| `frontend/src/components/graphs/StockCharts.tsx` | 15 | 2 | 0 | 0 | 13 | 3 |
| `frontend/src/pages/Graphs.tsx` | 15 | 1 | 0 | 0 | 14 | 1 |
| `frontend/src/services/api.ts` | 15 | 3 | 0 | 0 | 12 | 3 |
| `backend/tests/test_events.py` | 14 | 8 | 0 | 0 | 6 | 0 |
| `frontend/src/components/TickerTag.tsx` | 14 | 3 | 0 | 0 | 11 | 1 |
| `backend/services/news/rns.py` | 13 | 1 | 0 | 0 | 12 | 2 |
| `frontend/src/components/TrendingTickers.tsx` | 13 | 2 | 0 | 0 | 11 | 1 |
| `frontend/src/App.tsx` | 12 | 1 | 0 | 0 | 11 | 0 |
| `frontend/src/components/ArticleDialog.tsx` | 12 | 1 | 0 | 0 | 11 | 0 |
| `frontend/src/components/graphs/StockCharts.test.tsx` | 12 | 1 | 0 | 0 | 11 | 0 |
| `frontend/src/lib/router.ts` | 12 | 1 | 0 | 0 | 11 | 1 |
| `frontend/src/services/configApi.ts` | 12 | 2 | 0 | 0 | 10 | 0 |
| `frontend/src/services/newsApi.test.ts` | 12 | 0 | 0 | 0 | 12 | 0 |
| `backend/tests/test_graphs.py` | 11 | 9 | 0 | 0 | 2 | 0 |
| `frontend/src/components/ComboBox.tsx` | 11 | 3 | 0 | 0 | 8 | 1 |
| `frontend/src/components/PinnedTickers.tsx` | 11 | 1 | 0 | 0 | 10 | 1 |
| `backend/routes/news.py` | 10 | 0 | 0 | 0 | 10 | 4 |
| `frontend/src/components/AiSettingsToast.test.tsx` | 10 | 4 | 0 | 0 | 6 | 0 |
| `frontend/src/hooks/useAppConfig.ts` | 10 | 0 | 0 | 0 | 10 | 0 |
| `backend/tests/test_llm_optional.py` | 9 | 6 | 0 | 0 | 3 | 0 |
| `frontend/src/components/FilterBar.tsx` | 9 | 2 | 0 | 0 | 7 | 1 |
| `frontend/src/components/NewsImage.tsx` | 9 | 1 | 0 | 0 | 8 | 2 |
| `frontend/src/components/graphs/Chart.tsx` | 9 | 1 | 0 | 0 | 8 | 3 |
| `frontend/src/components/graphs/GraphCard.tsx` | 9 | 3 | 0 | 0 | 6 | 0 |
| `frontend/src/hooks/useStockNews.test.ts` | 9 | 0 | 0 | 0 | 9 | 0 |
| `frontend/src/hooks/useWatchlist.ts` | 9 | 1 | 0 | 0 | 8 | 1 |
| `backend/routes/stocks.py` | 8 | 0 | 0 | 0 | 8 | 3 |
| `backend/services/news/extract.py` | 8 | 0 | 0 | 0 | 8 | 1 |
| `frontend/src/components/Masthead.test.tsx` | 8 | 0 | 0 | 0 | 8 | 0 |
| `frontend/src/components/SearchBar.test.tsx` | 8 | 1 | 0 | 0 | 7 | 0 |
| `frontend/src/components/TickerStrip.tsx` | 8 | 2 | 0 | 0 | 6 | 1 |
| `frontend/src/lib/plotly.ts` | 8 | 1 | 0 | 0 | 7 | 0 |
| `frontend/src/main.tsx` | 8 | 0 | 0 | 0 | 8 | 2 |
| `frontend/src/services/newsApi.ts` | 8 | 1 | 0 | 0 | 7 | 0 |
| `backend/services/news/publishers.py` | 7 | 1 | 0 | 0 | 6 | 1 |
| `backend/tests/conftest.py` | 7 | 0 | 0 | 0 | 7 | 2 |
| `frontend/src/components/ImpactTag.tsx` | 7 | 2 | 0 | 0 | 5 | 0 |
| `frontend/src/hooks/useToast.ts` | 7 | 2 | 0 | 0 | 5 | 0 |
| `backend/import_sqlite.py` | 6 | 0 | 0 | 0 | 6 | 0 |
| `frontend/src/components/EditWatchlistDialog.tsx` | 6 | 3 | 0 | 0 | 3 | 0 |
| `frontend/src/hooks/useLiveUpdates.ts` | 6 | 1 | 0 | 0 | 5 | 0 |
| `frontend/src/hooks/useSentiments.ts` | 6 | 1 | 0 | 0 | 5 | 0 |
| `frontend/src/types/plotly.d.ts` | 6 | 1 | 0 | 0 | 5 | 0 |
| `backend/db/stocks.py` | 5 | 3 | 0 | 0 | 2 | 1 |
| `backend/seed_catalogue.py` | 5 | 0 | 0 | 0 | 5 | 2 |
| `frontend/src/components/Headline.tsx` | 5 | 1 | 0 | 0 | 4 | 1 |
| `frontend/src/components/LatestNews.tsx` | 5 | 0 | 0 | 0 | 5 | 0 |
| `frontend/src/components/Toast.tsx` | 5 | 2 | 0 | 0 | 3 | 0 |
| `frontend/src/config/api.ts` | 5 | 2 | 1 | 0 | 2 | 0 |
| `frontend/src/hooks/useGraphs.ts` | 5 | 1 | 0 | 0 | 4 | 0 |
| `frontend/src/hooks/useMoves.ts` | 5 | 1 | 0 | 0 | 4 | 0 |
| `backend/db/prices.py` | 4 | 2 | 0 | 0 | 2 | 1 |
| `backend/routes/watchlist.py` | 4 | 0 | 0 | 0 | 4 | 1 |
| `backend/services/calendar.py` | 4 | 0 | 0 | 0 | 4 | 0 |
| `backend/services/news/finviz.py` | 4 | 0 | 0 | 0 | 4 | 2 |
| `backend/services/news/google_news.py` | 4 | 0 | 0 | 0 | 4 | 1 |
| `backend/tests/test_live_sources.py` | 4 | 0 | 0 | 0 | 4 | 0 |
| `frontend/src/hooks/useSectors.ts` | 4 | 1 | 3 | 0 | 0 | 0 |
| `backend/main.py` | 3 | 0 | 0 | 0 | 3 | 0 |
| `backend/routes/system.py` | 3 | 0 | 0 | 0 | 3 | 0 |
| `backend/tests/test_normalize.py` | 3 | 1 | 0 | 0 | 2 | 0 |
| `backend/tests/test_seed.py` | 3 | 0 | 0 | 0 | 3 | 0 |
| `backend/tests/test_ws.py` | 3 | 0 | 0 | 0 | 3 | 0 |
| `frontend/src/components/AiSettingsDialog.test.tsx` | 3 | 0 | 0 | 0 | 3 | 0 |
| `frontend/src/components/ArticleDialog.test.tsx` | 3 | 0 | 0 | 0 | 3 | 0 |
| `frontend/src/services/insightsApi.ts` | 3 | 1 | 0 | 0 | 2 | 1 |
| `backend/db/flags.py` | 2 | 0 | 0 | 0 | 2 | 0 |
| `backend/db/sentiment.py` | 2 | 0 | 0 | 0 | 2 | 0 |
| `backend/routes/insights.py` | 2 | 0 | 0 | 0 | 2 | 0 |
| `backend/services/news/bing_news.py` | 2 | 0 | 0 | 0 | 2 | 0 |
| `backend/services/news/wires.py` | 2 | 0 | 0 | 0 | 2 | 1 |
| `frontend/src/components/ComboBox.test.tsx` | 2 | 0 | 0 | 0 | 2 | 0 |
| `frontend/src/hooks/useInsights.ts` | 2 | 0 | 0 | 0 | 2 | 0 |
| `frontend/src/lib/format.test.ts` | 2 | 0 | 0 | 0 | 2 | 0 |
| `frontend/src/lib/router.test.ts` | 2 | 0 | 0 | 0 | 2 | 0 |
| `frontend/src/services/watchlistApi.ts` | 2 | 0 | 0 | 0 | 2 | 0 |
| `backend/db/events.py` | 1 | 1 | 0 | 0 | 0 | 0 |
| `backend/services/news/images.py` | 1 | 1 | 0 | 0 | 0 | 0 |
| `frontend/src/components/Toast.test.tsx` | 1 | 0 | 0 | 0 | 1 | 0 |
| `frontend/src/hooks/useStockSearch.ts` | 1 | 1 | 0 | 0 | 0 | 0 |
| `frontend/src/services/configApi.test.ts` | 1 | 0 | 0 | 0 | 1 | 0 |
| `frontend/src/services/stockApi.ts` | 1 | 1 | 0 | 0 | 0 | 0 |

## Every block

ADR topics are the reviewers' suggestions. They are not yet consolidated: merge near-duplicates (for example `dedup-strategy` / `semantic-dedup`) when writing the ADRs.

<details><summary><code>backend/build_catalogue.py</code> (10)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 47 | Decision ⚓ | catalogue-build | Why NAME_FLOOR is 85 vs resolve's 55; verified |
| 53 | Decision | catalogue-build | Why these instrument types are seeded |
| 71 | Decision ⚓ | catalogue-build | Misses not persisted: Yahoo throttling makes misses transient |
| 82 | Decision ⚓ | catalogue-build | Random sample because catalogue head is unrepresentative |
| 101 | Decision | failure-containment | Explains tolerating a truncated progress line |
| 144 | Decision | failure-containment | Broad except keeps unattended sweep running |
| 154 | Decision ⚓ | catalogue-build | Miss-streak abort detects Yahoo throttling |
| 186 | Decision | catalogue-build | None record means cancelled, not a miss |
| 268 | Decision | catalogue-build | One-per-line JSON for row-level diffs |
| 290 | Decision ⚓ | http-rate-limiting | Rate pin must precede first request; verified 4/s start |

</details>

<details><summary><code>backend/db/connection.py</code> (6)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 33 | Decision ⚓ | schema-migrations | Fixed advisory lock id shared by API and scheduler |
| 79 | Tautology |  | Section banner restating the code below |
| 294 | Decision ⚓ | schema-migrations | Why _ALTERS exists without a migration framework |
| 301 | Decision ⚓ | schema-migrations | Rule: every post-ship column gets an ALTER line |
| 305 | Decision ⚓ | schema-migrations | Append-only, never reorder ALTER list |
| 354 | Decision | schema-migrations | PG version requirement for CREATE OR REPLACE TRIGGER |

</details>

<details><summary><code>backend/db/events.py</code> (1)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 59 | Tautology |  | Section banner restating the code below |

</details>

<details><summary><code>backend/db/flags.py</code> (1)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 25 | Decision | feature-flags | Flags default on for backward compatibility |

</details>

<details><summary><code>backend/db/news.py</code> (12)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 20 | Decision ⚓ | news-insert-batching | Chunk size tied to 16 columns and param ceiling; verified |
| 24 | Tautology |  | Section banner restating the code below |
| 35 | Decision | news-insert-batching | Multi-row INSERT for round trips; in-batch duplicates |
| 40 | Decision | news-insert-batching | Postgres 65535-parameter limit; 16 columns verified |
| 109 | Tautology |  | Section banner restating the code below |
| 116 | Decision ⚓ | news-paging-sort | Total-order tail required for safe offset paging |
| 118 | Decision ⚓ | news-paging-sort | Why the tie-breaker tail matters for sentiment sort |
| 126 | Decision | news-paging-sort | Coverage sort ranks by ticker coverage |
| 186 | Decision ⚓ | text-search | ILIKE keeps SQLite's case-insensitive search after port |
| 190 | Decision ⚓ | text-search | Wildcard escaping so % and _ search literally |
| 202 | Decision | news-paging-sort | Window function over filtered set, not table |
| 370 | Tautology |  | Section banner restating the code below |

</details>

<details><summary><code>backend/db/prices.py</code> (3)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 64 | Decision ⚓ | price-storage | COALESCE prevents close-only write blanking OHLC |
| 128 | Tautology |  | Section banner restating the code below |
| 221 | Tautology |  | Section banner restating the code below |

</details>

<details><summary><code>backend/db/sentiment.py</code> (1)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 21 | Decision | db-postgres-port | Postgres lacks boolean SUM; SQLite port note |

</details>

<details><summary><code>backend/db/stocks.py</code> (4)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 15 | Tautology |  | Section banner restating the code below |
| 28 | Tautology |  | Restates the dict-then-iterate ordering code |
| 46 | Decision ⚓ | text-search | ILIKE so lowercase name search still matches |
| 146 | Tautology |  | Section banner restating the code below |

</details>

<details><summary><code>backend/import_sqlite.py</code> (2)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 22 | Decision | sqlite-import | Table order irrelevant: no FKs; verified |
| 24 | Decision | sqlite-import | Ids regenerated as UUIDv7 during import |

</details>

<details><summary><code>backend/jobs.py</code> (8)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 16 | Decision | backfill-jobs | Per-symbol lock prevents duplicate month-long backfills |
| 21 | Decision ⚓ | scheduler-cadence | -inf not 0.0 because monotonic clock may start near zero |
| 26 | Decision ⚓ | data-retention | Intraday retention must cover attribution window |
| 31 | Tautology |  | Section banner restating the code below |
| 126 | Decision | data-retention | Shorter retention for 5m bars: table size |
| 131 | Decision | data-retention | Source-yield retention rationale |
| 138 | Tautology |  | Section banner restating the code below |
| 190 | Decision | scheduler-cadence | Manual refresh chooses quote vs full price pass |

</details>

<details><summary><code>backend/main.py</code> (2)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 35 | Decision | startup-sequence | Catch-up off request path so startup isn't blocked |
| 55 | Decision | api-cors | CORS credentials off: no cookies or auth |

</details>

<details><summary><code>backend/normalize.py</code> (24)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 16 | Tautology |  | Section banner restating the code below |
| 50 | Tautology |  | Restates isinstance numeric branch to _from_epoch |
| 61 | Decision | timestamp-parsing | Parse order: ISO first as cheapest, most common |
| 67 | Tautology |  | Names the format parsedate_to_datetime already implies |
| 73 | Tautology |  | Labels the fallback loop; adds no why |
| 84 | Decision ⚓ | timestamp-parsing | 1e11 threshold distinguishes seconds from milliseconds |
| 118 | Decision | market-sessions | Sessions kept separate to allow per-region narrowing |
| 123 | Tautology |  | Region labels duplicate the block comment above |
| 141 | Tautology |  | weekday() >= 5 plainly means weekend |
| 147 | Tautology |  | Section banner restating the code below |
| 149 | Decision | dedup-strategy | Tracking params stripped so duplicates share a URL |
| 205 | Tautology |  | Section banner restating the code below |
| 207 | Decision | dedup-strategy | Outlet suffix formats used by Google News and feeds |
| 212 | Decision ⚓ | dedup-strategy | Negations and finance verbs deliberately not stopwords |
| 229 | Decision ⚓ | dedup-strategy | Length guard: never strip short titles to nothing |
| 260 | Tautology |  | Section banner restating the code below |
| 262 | Decision | source-ranking | Source rank picks trustworthy copy; lower is better |
| 265 | Decision | source-ranking | Primary filings outrank reporting |
| 267 | Decision | source-ranking | Company press releases outrank rewrites |
| 278 | Decision | source-ranking | Aggregators rank low: second-hand attribution |
| 280 | Decision | source-ranking | Unresolved redirects ranked lowest for missing attribution |
| 291 | Tautology |  | endswith('.'+known) plainly matches subdomains |
| 298 | Tautology |  | Section banner restating the code below |
| 300 | Decision ⚓ | symbol-validation | Leading ^ allowed for Yahoo index symbols |

</details>

<details><summary><code>backend/routes/graphs.py</code> (12)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 34 | Decision | graph-analytics | MA windows measured in buckets, not weeks |
| 41 | Tautology |  | Section banner restating the code below |
| 107 | Tautology |  | Section banner restating the code below |
| 156 | Decision | graph-analytics | Zero spread yields zero divergence, not infinity |
| 200 | Tautology |  | Section banner restating the code below |
| 237 | Decision | graph-analytics | avg×n recovers totals for weighted mean |
| 253 | Tautology |  | Section banner restating the code below |
| 277 | Decision | graph-analytics | Candles use coarser grid with matching coverage |
| 290 | Tautology |  | Describes the loop; box-plot use is evident |
| 300 | Decision ⚓ | graph-analytics | No coverage is not neutral coverage in correlation |
| 364 | Decision | graph-analytics | Universe view needs only closes |
| 394 | Decision | graph-analytics | Divergence standardised only over stocks with both inputs |

</details>

<details><summary><code>backend/routes/insights.py</code> (1)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 49 | Decision | insights-trending | Flags sentiment drops, not chronic negativity |

</details>

<details><summary><code>backend/routes/news.py</code> (5)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 24 | Decision ⚓ | api-routing | Separate events router avoids /news/{id} shadowing |
| 61 | Decision ⚓ | news-feed-scope | None vs empty list carry different meanings |
| 66 | Decision | news-feed-scope | Free-text search not watchlist-scoped |
| 107 | Decision ⚓ | api-routing | per_stock bound equals limit to avoid 422 |
| 161 | Decision ⚓ | api-routing | Literal route must precede path-parameter route |

</details>

<details><summary><code>backend/routes/schemas.py</code> (19)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 32 | Decision | api-schema-semantics | Earnings fields semantics; null for non-US |
| 36 | Decision | api-schema-semantics | Social mentions separate from sentiment |
| 48 | Decision | api-schema-semantics | group vs industry semantics from Yahoo |
| 51 | Decision | api-schema-semantics | group field semantics; None on group rows |
| 76 | Decision | api-schema-semantics | None impact means unjudged, distinct from low |
| 80 | Decision | api-schema-semantics | movePercent only on trending endpoint |
| 82 | Decision | api-schema-semantics | storyId semantics; usually None |
| 136 | Decision | api-schema-semantics | Lower panel shows coverage, not volume |
| 145 | Tautology |  | Field-format annotations restate names; use Literal types |
| 152 | Decision | api-schema-semantics | MA windows in buckets so UI can label |
| 154 | Decision | api-schema-semantics | Defines drawdown and sentiment scale |
| 160 | Tautology |  | Restates samples field; class docstring covers alignment |
| 162 | Decision | api-schema-semantics | Return span narrower than requested timeframe |
| 170 | Decision | api-schema-semantics | dataThrough marks where data stops |
| 186 | Decision | api-schema-semantics | Divergence definition and None case |
| 241 | Decision | api-schema-semantics | Derived flags combine toggle with usable key |
| 251 | Tautology |  | Section banner restating the code below |
| 260 | Decision ⚓ | api-schema-semantics | Quote currency preferred; Trading212 catalogue currency wrong |
| 328 | Tautology |  | Section banner restating the code below |

</details>

<details><summary><code>backend/routes/stocks.py</code> (4)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 25 | Decision | search-ranking | Combined search cap matches search_stocks default; verified |
| 49 | Decision ⚓ | search-ranking | Dedupe by resolved symbol prevents following twice |
| 55 | Decision ⚓ | search-ranking | Yahoo relevance order first: underlying above derivatives |
| 177 | Decision ⚓ | price-storage | Re-read row because get_series may refresh it |

</details>

<details><summary><code>backend/routes/system.py</code> (1)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 76 | Decision | source-yield-telemetry | Per-source yields catch silently broken scrapers |

</details>

<details><summary><code>backend/routes/watchlist.py</code> (2)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 46 | Decision ⚓ | watchlist-add | Exact ticker required when following |
| 51 | Decision | watchlist-add | Exchange/currency deferred to backfill resolution |

</details>

<details><summary><code>backend/routes/ws.py</code> (8)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 37 | Decision ⚓ | live-updates-ws | Sync listener thread: psycopg async fails on ProactorEventLoop |
| 43 | Decision | live-updates-ws | Thread-per-socket accepted for single-user scale |
| 48 | Decision ⚓ | live-updates-ws | Leading-edge coalescing of notification bursts |
| 60 | Tautology |  | Names close code 1008; use a named constant |
| 73 | Decision ⚓ | live-updates-ws | Subscribe before accept to avoid missed notifications |
| 86 | Decision | live-updates-ws | Known limitation: dead clients noticed late |
| 107 | Decision | live-updates-ws | Timeout only bounds idle wait, push stays immediate |
| 113 | Decision ⚓ | live-updates-ws | finally sets subscribed so handshake never blocks |

</details>

<details><summary><code>backend/scheduler.py</code> (10)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 19 | Decision | scheduler-cadence | Minute quote job as gap-filler under stream |
| 29 | Decision | scheduler-cadence | Five-minute chart chain cadence |
| 39 | Decision ⚓ | scheduler-cadence | Intraday separate: spark 5m series lacks OHLC |
| 54 | Decision | scheduler-cadence | Fast lane cheap due to conditional GET |
| 62 | Stale |  | US close is 20:00 UTC in summer, not 21:30 |
| 65 | Decision | scheduler-cadence | Earnings refresh before US pre-market |
| 69 | Decision | scheduler-cadence | Social rides news cadence |
| 77 | Decision | scheduler-cadence | No catalogue job: instruments come from search |
| 91 | Decision | startup-sequence | Run all jobs on start instead of idling |
| 100 | Decision ⚓ | startup-sequence | Stream starts after price pass for minor_units |

</details>

<details><summary><code>backend/seed_catalogue.py</code> (2)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 29 | Decision ⚓ | catalogue-build | Empty currency must be NULL so to_stock fallback works |
| 57 | Decision ⚓ | catalogue-build | Pass CATALOGUE explicitly: defaults bind at definition |

</details>

<details><summary><code>backend/services/ai_service.py</code> (10)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 47 | Decision | llm-client | Key-rejected flag process-local on purpose |
| 88 | Decision ⚓ | llm-client | 180s timeout for slow reasoning model |
| 99 | Decision ⚓ | llm-client | max_tokens covers reasoning plus answer |
| 106 | Decision ⚓ | llm-client | Reasoning headroom costs nothing unless used |
| 111 | Decision ⚓ | llm-client | Only 401/403 disable; 429/5xx retried |
| 138 | Decision ⚓ | llm-client | Status read via getattr: SDK renames exception classes |
| 151 | Decision | llm-client | Log empty replies: usually token budget |
| 165 | Tautology |  | Section banner restating the code below |
| 196 | Tautology |  | Section banner restating the code below |
| 256 | Tautology |  | Restates the newer-article check below |

</details>

<details><summary><code>backend/services/calendar.py</code> (3)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 31 | Decision | earnings-calendar | 14-day lookahead trade-off |
| 34 | Decision | earnings-calendar | Nasdaq time markers normalised to pre/post |
| 86 | Decision | earnings-calendar | First hit is next date due to ordered scan |

</details>

<details><summary><code>backend/services/dedup.py</code> (28)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 57 | Decision ⚓ | dedup-strategy | Similarity threshold 88 with token_set_ratio |
| 63 | Decision | relevance-filtering | Intro to which sources may add unnamed articles |
| 65 | Decision | relevance-filtering | Finviz curated, so unnamed items kept as related |
| 69 | Decision ⚓ | relevance-filtering | Yahoo endpoints fall back to generic news |
| 74 | Decision | relevance-filtering | Sitemaps trusted via publisher ticker tags |
| 83 | Decision | relevance-filtering | Other-company headlines lead with their ticker |
| 87 | Decision ⚓ | relevance-filtering | Ticker regex deliberately case-sensitive |
| 95 | Decision ⚓ | relevance-filtering | Press releases deliberately not filtered as spam |
| 106 | Decision | relevance-filtering | Why churn filter exists |
| 111 | Decision ⚓ | relevance-filtering | Only unambiguous churn; informative headlines kept |
| 116 | Decision ⚓ | relevance-filtering | Curly apostrophes, unanchored patterns, padded subjects |
| 123 | Decision | relevance-filtering | Advice-question headlines carry no news |
| 132 | Tautology |  | Group label inside regex list |
| 136 | Tautology |  | Group label inside regex list |
| 143 | Tautology |  | Group label inside regex list |
| 152 | Tautology |  | Restates _LEGAL_SUFFIXES purpose |
| 171 | Tautology |  | Section banner restating the code below |
| 204 | Decision | relevance-filtering | Single distinctive word suffices for relevance |
| 249 | Tautology |  | Section banner restating the code below |
| 287 | Tautology |  | Section banner restating the code below |
| 319 | Decision | relevance-filtering | Curated sources still filtered for other-stock stories |
| 340 | Decision ⚓ | dedup-strategy | Sort order makes first claimant the cluster winner |
| 349 | Decision | dedup-strategy | Stored row kept and enriched, not replaced |
| 369 | Tautology |  | Section banner restating the code below |
| 405 | Decision ⚓ | dedup-strategy | Quality order means first examined is best copy |
| 410 | Decision | dedup-strategy | Semantic match mirrors lexical stored-row path |
| 480 | Decision | timestamp-parsing | Missing date treated as now, not discarded |
| 484 | Tautology |  | Restates the future-date guard |

</details>

<details><summary><code>backend/services/events.py</code> (19)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 35 | Decision | event-detection | Coarse impact tiers avoid fake precision |
| 39 | Decision | move-attribution | Reaction measured as window; timestamp unreliability |
| 44 | Decision | event-detection | Unclaimed articles default to low impact |
| 48 | Decision ⚓ | event-detection | Batch size pages prompts; latency/reasoning scale |
| 54 | Decision ⚓ | event-detection | Batch 40 after bodies doubled prompt size |
| 156 | Decision | event-detection | Token cost charged to first event only |
| 164 | Decision | event-detection | Every shown article gets a tier |
| 175 | Tautology |  | Section banner restating the code below |
| 198 | Decision | event-detection | Earnings date given since model can't infer it |
| 217 | Decision | event-detection | Body preferred, truncated to lead |
| 235 | Tautology |  | Section banner restating the code below |
| 254 | Decision | event-detection | Malformed event dropped individually, not batch |
| 280 | Decision ⚓ | event-detection | Out-of-range indices dropped, not clamped |
| 308 | Tautology |  | Section banner restating the code below |
| 310 | Decision ⚓ | move-attribution | 24 bars = two trading hours, gap-safe |
| 315 | Decision ⚓ | move-attribution | 72h settle covers weekends |
| 320 | Decision ⚓ | move-attribution | Max age matches intraday retention |
| 347 | Decision | move-attribution | Skip events with no backing articles |
| 350 | Decision | move-attribution | Skip when intraday bars missing; ages out |

</details>

<details><summary><code>backend/services/http_client.py</code> (24)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 58 | Decision ⚓ | http-browser-impersonation | Header sets kept internally consistent against bot detection |
| 105 | Decision | http-rate-limiting | Per-host rate rationale |
| 108 | Decision ⚓ | http-rate-limiting | SEC fair-access limit honoured as hard ceiling |
| 120 | Decision ⚓ | http-rate-limiting | SEC limit shared across hosts |
| 126 | Decision | http-rate-limiting | apewisdom low rate: one call hourly |
| 131 | Decision | http-rate-limiting | Burst window preserves old token-bucket burst |
| 139 | Tautology |  | Restates _PROBE_AFTER name |
| 171 | Tautology |  | Field definition restating name; see _acquire |
| 239 | Decision | failure-containment | Close errors swallowed so shutdown succeeds |
| 290 | Decision ⚓ | http-client-transport | HTTP/2 off: h2 hpack not thread-safe |
| 304 | Tautology |  | Section banner restating the code below |
| 328 | Tautology |  | Restates _acquire failure return |
| 355 | Decision | http-caching | 304 served from cache; clean limiter signal |
| 360 | Decision | http-caching | Evicted entry falls through as a miss |
| 367 | Decision ⚓ | http-rate-limiting | 404s must not trigger rate probing |
| 438 | Tautology |  | Section banner restating the code below |
| 466 | Decision | http-rate-limiting | Jitter removed: distinct slots desynchronise |
| 470 | Decision ⚓ | http-rate-limiting | Recheck breaker after sleeping |
| 495 | Decision | http-browser-impersonation | Rotate fingerprint on throttle |
| 524 | Tautology |  | Section banner restating the code below |
| 531 | Decision ⚓ | http-caching | Conditional headers applied last |
| 608 | Decision | http-caching | Wholesale cache clear accepted at this scale |
| 642 | Decision | http-rate-limiting | Retry-After capped at 120s to fail over |
| 651 | Tautology |  | Restates the module-level instance |

</details>

<details><summary><code>backend/services/news/__init__.py</code> (16)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 52 | Decision | news-source-routing | Fast lane sources and why |
| 73 | Decision | news-source-routing | Google News only source with deep history |
| 86 | Decision | news-source-routing | Wires pulled once, cover non-US issuers |
| 92 | Decision ⚓ | news-source-routing | Ticker-tag match only for US listings |
| 99 | Decision | news-source-routing | Finviz/Nasdaq/EDGAR US-only |
| 103 | Decision ⚓ | news-source-routing | EDGAR skip named to avoid dead-scraper signal |
| 111 | Decision ⚓ | news-source-routing | Full-text EDGAR deliberately not in fast lane |
| 122 | Decision ⚓ | news-source-routing | RNS gated inversely to EDGAR |
| 136 | Decision ⚓ | source-yield-telemetry | Yields counted before merge loses attribution |
| 163 | Decision | failure-containment | Telemetry failures must not fail scrape |
| 193 | Decision | news-source-routing | Suppress empty-result log on fast lane |
| 211 | Decision ⚓ | news-refresh-pipeline | Body extraction precedes scoring and events |
| 223 | Decision | failure-containment | LLM failure degrades refresh, doesn't fail it |
| 247 | Decision ⚓ | news-refresh-pipeline | Backfill skips event detection |
| 272 | Decision ⚓ | news-refresh-pipeline | Story linking after all stocks refresh |
| 281 | Decision | news-refresh-pipeline | Fast lane skips images and pruning |

</details>

<details><summary><code>backend/services/news/bing_news.py</code> (1)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 75 | Decision | news-source-domains | Why publisher fallback only when unwrap failed. |

</details>

<details><summary><code>backend/services/news/extract.py</code> (3)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 33 | Decision | article-extraction | Why 4000-char cap. |
| 37 | Decision ⚓ | article-extraction | trafilatura returns junk for walls; min length guards. |
| 58 | Decision | refresh-error-isolation | Malformed page must not fail refresh. |

</details>

<details><summary><code>backend/services/news/finviz.py</code> (3)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 26 | Decision ⚓ | finviz-timestamps | Finviz times are NY with no zone marker. |
| 49 | Decision ⚓ | finviz-timestamps | Date carried across time-only rows. |
| 71 | Decision | news-source-domains | Finviz-hosted copies attributed to publisher. |

</details>

<details><summary><code>backend/services/news/google_news.py</code> (2)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 32 | Decision | google-news | Edition rotation spreads cache keys and outlet mix. |
| 118 | Decision ⚓ | google-news | Google suffix stripped so dedup compares cleanly. |

</details>

<details><summary><code>backend/services/news/images.py</code> (1)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 39 | Tautology |  | Restates the img fallback loop. |

</details>

<details><summary><code>backend/services/news/publishers.py</code> (3)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 99 | Decision ⚓ | news-source-domains | Bing 'on MSN' attribution quirk. |
| 116 | Tautology |  | Restates the dot/no-space check. |
| 120 | Decision | news-source-domains | No guessed domain: protects source ranking. |

</details>

<details><summary><code>backend/services/news/rns.py</code> (5)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 52 | Decision | source-caching | Shared index page cached per news cadence. |
| 59 | Decision | rns-parsing | Documents external URL shape; ticker optional. |
| 67 | Tautology |  | Examples restate the regex. |
| 123 | Decision ⚓ | rns-parsing | Slug trusted over anchor text; differs by listing. |
| 136 | Decision ⚓ | rns-parsing | Title format feeds relevance filter and dedup. |

</details>

<details><summary><code>backend/services/news/sec_edgar.py</code> (13)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 59 | Decision | sec-edgar | Scan bound rationale. |
| 64 | Decision ⚓ | sec-edgar | Prefix matching deliberately catches amendments. |
| 66 | Decision | sec-edgar | Why each form type counts as material. |
| 82 | Decision | sec-edgar | Insider forms counted not published. |
| 85 | Decision | sec-edgar | Full-text form selection rationale. |
| 139 | Decision | sec-edgar | EDGAR CIK padding quirk; matches format string. |
| 225 | Decision | sec-edgar | Drop redundant description in titles. |
| 234 | Decision ⚓ | sec-edgar | acceptanceDateTime needed for real-time ordering. |
| 281 | Tautology |  | Section banner. |
| 300 | Decision ⚓ | sec-edgar | Quoted phrase avoids over-broad matching. |
| 337 | Decision | sec-edgar | Skip own filings; already in submissions feed. |
| 340 | Decision ⚓ | sec-edgar | form over file_type for exhibits. |
| 349 | Decision ⚓ | sec-edgar | Title names both for relevance filter. |

</details>

<details><summary><code>backend/services/news/sitemaps.py</code> (10)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 58 | Tautology |  | Restates tuple shape visible in the entries. |
| 60 | Decision | news-sitemaps | Excluded bot-written path. |
| 64 | Decision | news-sitemaps | Excluded opinion path. |
| 66 | Decision | news-sitemaps | Name-matched UK source. |
| 70 | Decision | news-sitemaps | Publisher exchange aliases. |
| 76 | Decision ⚓ | news-sitemaps | COMP collision with Nasdaq index. |
| 82 | Decision ⚓ | news-sitemaps | MarketWatch sitemap runs long; age cap. |
| 86 | Decision | source-caching | Cache TTL matched to hourly lane. |
| 149 | Decision | news-sitemaps | Non-urlset means index or bot page. |
| 195 | Decision ⚓ | news-sitemaps | Whitespace in tags broke matching. |

</details>

<details><summary><code>backend/services/news/wires.py</code> (1)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 50 | Decision ⚓ | source-caching | TTL tied to fast-lane cadence. |

</details>

<details><summary><code>backend/services/prices.py</code> (21)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 83 | Decision | price-sources | CNBC needs country codes for some suffixes. |
| 110 | Tautology |  | Section banner. |
| 263 | Decision | price-history-fallback | Fixed fallback window rationale. |
| 281 | Decision ⚓ | price-history-fallback | Yahoo early stamps for AX/NZ; skip fallback. |
| 288 | Decision ⚓ | price-history-fallback | Whole-day stamps keep URL cacheable. |
| 341 | Decision ⚓ | minor-unit-currency | Volume never divided by divisor. |
| 359 | Tautology |  | Section banner. |
| 428 | Decision ⚓ | split-adjustment | Ordering of corporate actions before backfill. |
| 440 | Decision ⚓ | price-history-fallback | Grace days cover weekends/holidays. |
| 445 | Decision | price-history-fallback | In-memory tracking trade-off. |
| 521 | Decision ⚓ | split-adjustment | Adjust before insert to avoid double-split. |
| 530 | Decision ⚓ | price-bar-timestamps | Midnight UTC stamps: one row per day. |
| 566 | Decision | split-adjustment | record_split is the idempotency guard. |
| 587 | Tautology |  | Section banner. |
| 589 | Decision ⚓ | intraday-bars | 1d range avoids redownloading stored bars. |
| 620 | Decision | iso-timestamp-ordering | Fixed-width string compare is clock order. |
| 628 | Decision ⚓ | intraday-bars | Session window wraps midnight UTC. |
| 672 | Decision | refresh-error-isolation | Per-symbol failure isolation. |
| 748 | Decision | iso-timestamp-ordering | ISO string order; missing sorts stale. |
| 760 | Decision ⚓ | price-refresh-ordering | Classification after quote so it can't cost price. |
| 766 | Decision | refresh-error-isolation | Per-symbol failure isolation. |

</details>

<details><summary><code>backend/services/sentiment_service.py</code> (19)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 25 | Decision | sentiment-scoring | Lexicon scale and market polarity. |
| 28 | Tautology |  | Group label inside lexicon dict. |
| 34 | Tautology |  | Group label inside lexicon dict. |
| 59 | Tautology |  | Group label inside lexicon dict. |
| 64 | Tautology |  | Group label inside lexicon dict. |
| 70 | Tautology |  | Group label inside lexicon dict. |
| 88 | Decision ⚓ | sentiment-scoring | Direction words missing from stock VADER. |
| 93 | Decision ⚓ | sentiment-scoring | Hedge words neutralised deliberately. |
| 97 | Decision ⚓ | sentiment-scoring | VADER whitespace tokenising forces phrase collapse. |
| 132 | Decision | sentiment-scoring | Neutralised noise words. |
| 149 | Tautology |  | Restates the lexicon.update line. |
| 163 | Decision ⚓ | sentiment-scoring | Only some heads tolerate gaps. |
| 170 | Decision ⚓ | sentiment-scoring | Gap of three due to hyphen tokens. |
| 183 | Decision ⚓ | sentiment-scoring | Longest-first alternation ordering matters. |
| 191 | Tautology |  | Restates what the dict comprehension builds. |
| 206 | Decision | sentiment-scoring | Qualifiers skipped; endpoints carry meaning. |
| 294 | Decision ⚓ | sentiment-scoring | FinBERT neutral tie-broken by lexicon. |
| 301 | Tautology |  | Section banner. |
| 303 | Decision ⚓ | sentiment-scoring | Title weight; equal weighting flipped results. |

</details>

<details><summary><code>backend/services/stream.py</code> (12)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 60 | Decision | price-stream | Resubscribe also picks up cross-process follows. |
| 65 | Decision ⚓ | price-stream | Yahoo marketHours enum values. |
| 68 | Decision ⚓ | price-stream | Replayed ticks; 30 min age cap reasoning. |
| 95 | Tautology |  | Labels the except branch; adds nothing. |
| 108 | Tautology |  | Restates dict shapes from names. |
| 127 | Tautology |  | Labels the except branch; adds nothing. |
| 133 | Decision ⚓ | price-stream | Regular session only, consistent with poll. |
| 137 | Decision ⚓ | price-stream | Tick time, not arrival, guards replay. |
| 143 | Decision ⚓ | price-stream | Never guess divisor: 100x error. |
| 146 | Excuse |  | Unverified guard with explicit upgrade path; a TODO. |
| 160 | Decision ⚓ | price-stream | None currency relies on COALESCE. |
| 178 | Decision ⚓ | price-stream | Several short names share one listing. |

</details>

<details><summary><code>backend/services/symbols.py</code> (21)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 26 | Decision | symbol-resolution | Rank semantics and code source. |
| 28 | Decision | symbol-resolution | Why US primaries rank first. |
| 32 | Tautology |  | Region label restating exchange codes. |
| 34 | Decision | symbol-resolution | XETRA chosen for volume. |
| 36 | Tautology |  | Region label restating exchange codes. |
| 39 | Tautology |  | Region label restating exchange codes. |
| 41 | Decision | symbol-resolution | Regional German venues ranked low. |
| 43 | Tautology |  | Region label restating exchange codes. |
| 45 | Tautology |  | Region label restating exchange codes. |
| 54 | Tautology |  | Restates the allowed-types set. |
| 57 | Decision ⚓ | symbol-resolution | Name-match floor threshold. |
| 61 | Decision | symbol-resolution | Reject leveraged wrappers. |
| 85 | Decision ⚓ | symbol-resolution | LSE international board penalty. |
| 126 | Decision ⚓ | symbol-resolution | Ticker collisions across exchanges. |
| 141 | Decision ⚓ | symbol-resolution | quoteSummary needs crumb; use search payload. |
| 153 | Decision | symbol-resolution | Sort-key priority intent. |
| 180 | Decision ⚓ | symbol-resolution | Local codes need name search for US listing. |
| 192 | Decision | symbol-resolution | Verify candidate actually prices. |
| 215 | Tautology |  | Section banner. |
| 217 | Decision | symbol-resolution | Vocabulary mapping for catalogue consistency. |
| 237 | Decision ⚓ | symbol-resolution | Validation guards URL interpolation. |

</details>

<details><summary><code>backend/services/yahoo.py</code> (19)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 23 | Decision ⚓ | yahoo-api-quirks | Two hosts give extra throttle headroom. |
| 35 | Decision | minor-unit-currency | Minor unit quotes converted to major. |
| 38 | Decision | minor-unit-currency | Which venues quote minor units. |
| 50 | Decision | minor-unit-currency | Unknown currency passed through, no guess. |
| 76 | Decision ⚓ | source-caching | Intraday intervals must bypass cache. |
| 79 | Decision ⚓ | price-stream | Divisor learned from chart; GIL thread-safety. |
| 87 | Tautology |  | Section banner. |
| 134 | Decision ⚓ | yahoo-api-quirks | Null OHLC handling; no zero defaults. |
| 148 | Decision ⚓ | minor-unit-currency | Volume not scaled by divisor. |
| 161 | Decision ⚓ | yahoo-api-quirks | Previous-close field precedence. |
| 195 | Decision ⚓ | yahoo-api-quirks | Spark 20-symbol limit; 21 fails whole request. |
| 223 | Decision | refresh-error-isolation | Failed chunk doesn't fail the rest. |
| 234 | Decision ⚓ | price-stream | Spark teaches stream divisor sooner. |
| 275 | Decision ⚓ | minor-unit-currency | Dividends scaled, volume not. |
| 326 | Tautology |  | Section banner. |
| 328 | Decision | price-stream | Unknown protobuf fields skipped by wire type. |
| 362 | Tautology |  | Labels an obvious truncation branch. |
| 364 | Decision | price-stream | Groups wire type absent from schema. |
| 402 | Tautology |  | Section banner. |

</details>

<details><summary><code>backend/settings.py</code> (22)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 36 | Decision | config-defaults | Default DSN matches local install. |
| 40 | Decision | config-defaults | Pool size rationale. |
| 49 | Decision ⚓ | local-only-security | No auth; loopback bind required. |
| 55 | Decision ⚓ | local-only-security | No CORS wildcard on unauthenticated API. |
| 65 | Decision ⚓ | local-only-security | Preview port needed or build renders empty. |
| 72 | Decision | refresh-cadence | Three cadences; closed markets not polled. |
| 86 | Decision | refresh-cadence | Fast lane for time-sensitive sources. |
| 89 | Tautology |  | Unit/label restating setting name. |
| 92 | Tautology |  | Section banner. |
| 95 | Tautology |  | Unit/label restating setting name. |
| 98 | Tautology |  | Restates the flag's meaning. |
| 101 | Decision | article-extraction | Body fetch limit kept small on purpose. |
| 106 | Tautology |  | Unit/label restating setting name. |
| 108 | Decision | sentiment-scoring | Backend trade-off: VADER vs FinBERT. |
| 113 | Decision | semantic-dedup | Third pass needs opt-in embedding extra. |
| 119 | Decision | semantic-dedup | Empty model is off switch. |
| 124 | Decision ⚓ | semantic-dedup | Deliberately high cosine threshold. |
| 131 | Decision | http-browser-impersonation | OpenSSL TLS fingerprint blocked by Cloudflare. |
| 138 | Decision | http-browser-impersonation | Opt-in curl_cffi impersonation. |
| 143 | Decision ⚓ | sec-edgar | SEC enforces contact UA; opt-in source. |
| 158 | Tautology |  | Section banner. |
| 161 | Decision ⚓ | llm-provider-config | DeepSeek retires aliases; model env-overridable. |

</details>

<details><summary><code>backend/tests/conftest.py</code> (3)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 46 | Decision ⚓ | test-isolation | Seed must not load in tests. |
| 67 | Decision ⚓ | test-isolation | Reset module-global key latch between tests. |
| 124 | Decision | test-isolation | Only network stubbed; DB query exercised. |

</details>

<details><summary><code>backend/tests/test_api.py</code> (10)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 14 | Decision | test-relative-dates | Relative dates avoid window ageing. |
| 129 | Tautology |  | Restates the test line/assertion. |
| 219 | Tautology |  | Restates the test line/assertion. |
| 307 | Decision | test-relative-dates | Fixed dates would fail on calendar boundary. |
| 491 | Tautology |  | Restates the test line/assertion. |
| 520 | Decision | test-fixtures | Relies on stocked_db fixture value (verified). |
| 535 | Decision | test-fixtures | Explains fixture state for ranking. |
| 639 | Decision | symbol-resolution | Follow defers resolution to backfill. |
| 777 | Decision | test-fixtures | Live payload shape; null rows not failure. |
| 946 | Decision | test-fixtures | Why fixture shape matters for signal. |

</details>

<details><summary><code>backend/tests/test_dedup.py</code> (17)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 41 | Decision | relevance-filter | Substring false-positive cases guarded. |
| 95 | Tautology |  | Restates the test line/assertion. |
| 103 | Decision | churn-filter | Real live-feed phrasing of advice questions. |
| 112 | Tautology |  | Restates the test line/assertion. |
| 119 | Tautology |  | Restates the test line/assertion. |
| 126 | Tautology |  | Restates the test line/assertion. |
| 140 | Decision | churn-filter | Why analyst actions must be kept. |
| 143 | Tautology |  | Restates the test line/assertion. |
| 146 | Tautology |  | Restates the test line/assertion. |
| 150 | Decision | churn-filter | Real headlines patterns must not swallow. |
| 328 | Tautology |  | Section banner. |
| 342 | Decision | semantic-dedup | Why two-axis vectors suffice. |
| 346 | Tautology |  | Restates the test line/assertion. |
| 385 | Tautology |  | Restates the test line/assertion. |
| 496 | Decision | semantic-dedup | Only cluster winners reach embedder. |
| 529 | Tautology |  | Restates the test line/assertion. |
| 549 | Tautology |  | Section banner. |

</details>

<details><summary><code>backend/tests/test_events.py</code> (12)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 43 | Decision | event-detection | Distinct headlines avoid clustering collapse. |
| 81 | Tautology |  | Restates the test line/assertion. |
| 97 | Decision | llm-optional | Summaries toggle must not gate detection. |
| 120 | Decision | event-detection | 1-based article numbering protocol. |
| 192 | Tautology |  | Restates the test line/assertion. |
| 194 | Tautology |  | Restates the test line/assertion. |
| 196 | Tautology |  | Restates the test line/assertion. |
| 285 | Decision | event-detection | Per-page failure isolation guarded. |
| 327 | Tautology |  | Restates the test line/assertion. |
| 340 | Tautology |  | Restates the test line/assertion. |
| 365 | Decision | uuidv7-ids | UUIDv7 chronological ordering invariant. |
| 391 | Tautology |  | Restates the test line/assertion. |

</details>

<details><summary><code>backend/tests/test_graphs.py</code> (8)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 52 | Tautology |  | Restates the test line/assertion. |
| 84 | Tautology |  | Restates the test line/assertion. |
| 187 | Tautology |  | Restates the test line/assertion. |
| 233 | Decision | sentiment-scoring | Threshold boundary is strict (verified 0.2). |
| 294 | Tautology |  | Restates the test line/assertion. |
| 300 | Tautology |  | Restates the test line/assertion. |
| 313 | Tautology |  | Restates the test line/assertion. |
| 318 | Tautology |  | Restates the test line/assertion. |

</details>

<details><summary><code>backend/tests/test_http_client.py</code> (17)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 161 | Tautology |  | Restates the test line/assertion. |
| 164 | Tautology |  | Restates the test line/assertion. |
| 190 | Tautology |  | Restates the test line/assertion. |
| 201 | Tautology |  | Restates the test line/assertion. |
| 204 | Tautology |  | Restates the test line/assertion. |
| 249 | Decision | http-rate-limiting | 304s count as headroom evidence. |
| 288 | Decision | http-rate-limiting | Rate floor clamps halving (verified). |
| 311 | Decision | http-rate-limiting | Pinned rate isolates pacing from probe. |
| 314 | Decision | http-rate-limiting | Burst allowance arithmetic. |
| 332 | Decision | http-rate-limiting | Regression: concurrent waiters shared slot. |
| 381 | Tautology |  | Restates the test line/assertion. |
| 449 | Tautology |  | Restates the test line/assertion. |
| 527 | Tautology |  | Section banner. |
| 571 | Tautology |  | Restates the test line/assertion. |
| 643 | Decision ⚓ | http-browser-impersonation | Barrier needed or test is vacuous. |
| 655 | Tautology |  | Restates the test line/assertion. |
| 714 | Tautology |  | Restates the test line/assertion. |

</details>

<details><summary><code>backend/tests/test_live_sources.py</code> (2)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 30 | Decision | live-source-tests | Liquid ticker avoids ambiguous empties. |
| 84 | Decision | live-source-tests | Empty full-text is a valid answer. |

</details>

<details><summary><code>backend/tests/test_llm_optional.py</code> (8)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 33 | Tautology |  | Section banner. |
| 135 | Tautology |  | Section banner. |
| 203 | Decision | llm-optional | Ungraded vs low distinction. |
| 223 | Tautology |  | Section banner. |
| 286 | Tautology |  | Restates the test line/assertion. |
| 298 | Tautology |  | Section banner. |
| 355 | Tautology |  | Section banner. |
| 398 | Decision | llm-optional | Wanted-on vs can-run distinction. |

</details>

<details><summary><code>backend/tests/test_news_parsers.py</code> (7)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 216 | Decision | news-relevance-filtering | Explains multilingual wire trap the fixture guards against |
| 492 | Decision | sentiment-scoring | States what test guards: scorer reads article body |
| 551 | Tautology |  | Section banner |
| 553 | Decision | fixture-provenance | Why fixture is synthetic: licensing, public repo |
| 759 | Tautology |  | Section banner |
| 761 | Decision | fixture-provenance | Synthetic fixture rationale and real publisher shapes |
| 1034 | Decision | news-relevance-filtering | States invariant the assertion guards |

</details>

<details><summary><code>backend/tests/test_news_sources.py</code> (9)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 16 | Decision | news-source-quirks | Bing redirect and MSN attribution quirks |
| 57 | Decision | sec-edgar-filings | Documents external SEC columnar response shape |
| 79 | Decision | sec-edgar-filings | External SEC ticker map keyed by row index |
| 317 | Decision | news-source-lanes | Why RNS is skipped for New York listing |
| 394 | Decision | news-source-lanes | Explains which sources skip a London listing |
| 402 | Decision | news-source-lanes | Wires not US-gated; covers London listings |
| 444 | Tautology |  | Section banner |
| 478 | Decision | sec-edgar-filings | Only 8-K reaches feed; insider forms counted |
| 603 | Decision | sec-edgar-filings | Why headline names both stock and filer |

</details>

<details><summary><code>backend/tests/test_normalize.py</code> (3)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 31 | Tautology |  | Labels the obviously millisecond value |
| 61 | Decision | datetime-parsing | Why alphabetical sort would be meaningless |
| 167 | Decision | market-hours | Verified: dates are Saturday/Sunday; explains fixture choice |

</details>

<details><summary><code>backend/tests/test_prices.py</code> (34)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 55 | Decision | price-currency-units | Yahoo minor-unit codes ILA/ZAC meaning |
| 93 | Decision | price-currency-units | Invariant: percent unaffected by unit conversion |
| 242 | Tautology |  | Restates the asserted split arithmetic |
| 252 | Tautology |  | Restates the loop |
| 291 | Decision | cnbc-price-api | External CNBC response quirks: pence, strings, no currency |
| 312 | Decision | cnbc-price-api | CNBC unknown symbol returns HTTP 200 |
| 374 | Decision | cnbc-price-api | Why unadjusted, whole-day URL stamps |
| 378 | Decision | price-currency-units | CNBC labels agorot as shekels |
| 431 | Decision | test-isolation | Module-global memo must be reset per test |
| 525 | Decision | stock-split-adjustment | Explains unadjusted split fixture scale |
| 648 | Decision | nasdaq-session-quotes | Nasdaq blocks swap meaning by session |
| 779 | Tautology |  | Section banner |
| 837 | Tautology |  | Restates the returned None |
| 869 | Tautology |  | Inline labels restating assertions |
| 896 | Decision | spark-batch-quotes | Labels why each fixture stock is excluded |
| 925 | Tautology |  | Section banner |
| 927 | Decision | intraday-session-window | Verified epoch values; documents magic timestamps |
| 997 | Decision | intraday-session-window | Explains which bars are pre-market |
| 1015 | Decision | intraday-session-window | Stale-day bars versus session block |
| 1031 | Tautology |  | In/out labels restate the test |
| 1076 | Decision | move-attribution | Why base bar is the one containing story |
| 1081 | Decision | move-attribution | 24 five-minute bars equals two hours |
| 1083 | Tautology |  | Restates fixture values |
| 1095 | Decision | move-attribution | Why window counts bars not clock time |
| 1146 | Decision | move-attribution | Explains backdating for settle window |
| 1157 | Decision | move-attribution | Invariant: events measured once |
| 1195 | Tautology |  | Labels restate expected prune outcome |
| 1199 | Tautology |  | Labels restate expected prune outcome |
| 1248 | Decision | test-isolation | Why setattr to its own value |
| 1265 | Decision | price-refresh-scheduling | Start-up pass must run regardless |
| 1286 | Tautology |  | Restates loop of 13 five-minute ticks |
| 1306 | Tautology |  | Restates preceding call |
| 1340 | Tautology |  | Restates the setattr |
| 1350 | Tautology |  | Restates the arithmetic expression |

</details>

<details><summary><code>backend/tests/test_seed.py</code> (1)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 66 | Decision | catalogue-seeding | Which fields seed refreshes versus preserves |

</details>

<details><summary><code>backend/tests/test_stream.py</code> (26)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 22 | Decision | streaming-quotes | Provenance of captured stream fixtures |
| 30 | Decision | streaming-quotes | Provenance of captured stream fixtures |
| 37 | Decision | streaming-quotes | Stream replays stale FTSE as regular session |
| 60 | Decision | streaming-quotes | Protobuf zigzag encoding explained |
| 80 | Tautology |  | Restates WAIT sentinel semantics |
| 133 | Tautology |  | Section banner |
| 145 | Decision | streaming-quotes | Truncated capture must still be refused |
| 195 | Tautology |  | Section banner |
| 201 | Decision | streaming-quotes | Why stale ticks must not be re-flushed |
| 208 | Decision | price-currency-units | Percent stored as percent, not fraction |
| 210 | Decision | streaming-quotes | None currency keeps stored value |
| 222 | Tautology |  | Restates the fixture setup |
| 236 | Decision | streaming-quotes | Delayed exchange case for tick age |
| 238 | Tautology |  | Restates the None parameter |
| 241 | Decision | streaming-quotes | Old tick would wrongly block the poll |
| 253 | Decision | streaming-quotes | Shared listing must update all short names |
| 270 | Decision | streaming-quotes | Subscribed but deliberately not stored |
| 275 | Tautology |  | Restates the del line |
| 287 | Decision | streaming-quotes | Verified FLUSH_SECONDS=5; maps WAITs to time |
| 308 | Tautology |  | Restates the assertion |
| 310 | Decision | streaming-quotes | Failed flush keeps quote for next window |
| 315 | Tautology |  | Section banner |
| 349 | Tautology |  | Section banner |
| 376 | Decision | price-refresh-scheduling | Why only 6RJ0 is polled |
| 386 | Tautology |  | Restates the setup line |
| 394 | Decision | price-refresh-scheduling | Hourly pass re-stamps, so poll empties |

</details>

<details><summary><code>backend/tests/test_ws.py</code> (2)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 23 | Decision | ws-change-notifications | DB trigger decouples writers from /ws |
| 46 | Decision | ws-change-notifications | Round trip needed to read notifications |

</details>

<details><summary><code>frontend/scripts/serve-dist.mjs</code> (9)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 2 | Tautology |  | Restates the script purpose |
| 4 | Decision | dist-server | Why custom server instead of vite preview |
| 8 | Decision | dist-server | Deliberate in-memory cache trade-off, scale limit |
| 11 | Decision | dist-server | Why no HTTP/2/3: certificate constraint |
| 16 | Tautology |  | Usage line; package.json serve script covers it |
| 40 | Decision | dist-server | Why compressed formats are skipped |
| 66 | Decision ⚓ | dist-server | Path traversal guard depends on normalize ordering |
| 72 | Tautology |  | Labels obvious index.html fallback |
| 86 | Decision ⚓ | dist-server | Cache-control split: immutable assets, uncached HTML |

</details>

<details><summary><code>frontend/src/App.tsx</code> (5)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 7 | Decision | frontend-bundle-splitting | Verified seven charts; why Graphs lazy-loaded |
| 12 | Tautology |  | Summary restating the component |
| 14 | Decision | frontend-routing | Why no react-router or theme provider |
| 22 | Decision | api-client-retry | Why retry once against local API |
| 34 | Decision | frontend-bundle-splitting | Why blank Suspense fallback, no spinner |

</details>

<details><summary><code>frontend/src/components/AiSettingsDialog.test.tsx</code> (2)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 46 | Decision | ai-settings-ux | Why toggle sends only changed flag |
| 80 | Decision | ai-settings-ux | Test guards warning scoped to one row |

</details>

<details><summary><code>frontend/src/components/AiSettingsDialog.tsx</code> (7)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 14 | Tautology |  | Prop doc summary; reason follows in next block |
| 16 | Decision ⚓ | a11y-dialog-live-regions | Radix aria-hidden silences outside live region |
| 35 | Decision | dependency-minimalism | Native checkbox chosen over custom switch |
| 51 | Decision | ai-settings-ux | Why inert flag shows explanation |
| 59 | Tautology |  | Summary restating the component |
| 61 | Decision | ai-settings-ux | Why toggle copy says scraping continues |
| 127 | Decision ⚓ | a11y-dialog-live-regions | Toast must stay inside portal |

</details>

<details><summary><code>frontend/src/components/AiSettingsToast.test.tsx</code> (7)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 11 | Tautology |  | Summary restating test purpose |
| 13 | Decision | ai-settings-ux | Glue test guards silent no-op toggle |
| 43 | Decision | a11y-dialog-live-regions | Mirrors Home wiring for aria-live |
| 85 | Tautology |  | Inline label restating click |
| 88 | Tautology |  | Inline label restating click |
| 102 | Tautology |  | Restates the assertion |
| 126 | Decision | ai-settings-ux | Switch reverts to server state on failure |

</details>

<details><summary><code>frontend/src/components/ArticleDialog.test.tsx</code> (2)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 50 | Decision | article-dialog | Link is sole route to article |
| 70 | Decision | article-dialog | No-summary is the common case |

</details>

<details><summary><code>frontend/src/components/ArticleDialog.tsx</code> (5)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 22 | Tautology |  | Summary restating the component |
| 24 | Decision | article-dialog | Why AI summary is explicit, not automatic |
| 30 | Decision | frontend-bundle-splitting | Verified lazy in Home; why lazy-loaded |
| 37 | Decision | article-dialog | Stored text preferred over generated |
| 100 | Decision | accessible-names | Radix description requirement, hidden when empty |

</details>

<details><summary><code>frontend/src/components/ComboBox.test.tsx</code> (1)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 67 | Decision | combobox | Test guards stale query text |

</details>

<details><summary><code>frontend/src/components/ComboBox.tsx</code> (6)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 7 | Tautology |  | Prop doc restating hint |
| 18 | Tautology |  | Prop doc restating emptyHint |
| 24 | Tautology |  | Summary restating the component |
| 26 | Decision | combobox | Caller-owned query enables two uses |
| 32 | Decision | dependency-minimalism | Hand-rolled instead of cmdk+popover |
| 52 | Decision ⚓ | combobox | Blur fires before option click |

</details>

<details><summary><code>frontend/src/components/EditWatchlistDialog.tsx</code> (2)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 18 | Tautology |  | History and description; lazy-load stated elsewhere |
| 22 | Decision | dependency-minimalism | Radix without shadcn wrapper |

</details>

<details><summary><code>frontend/src/components/FilterBar.tsx</code> (3)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 11 | Tautology |  | Summary restating the component |
| 14 | Decision | layout-alignment | Shared tabs replace back links |
| 25 | Decision ⚓ | layout-alignment | Verified w-80; fixed width stops tab jumping |

</details>

<details><summary><code>frontend/src/components/Headline.tsx</code> (2)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 9 | Tautology |  | Summary restating the component |
| 11 | Decision ⚓ | accessible-names | Button cannot contain heading; nesting order |

</details>

<details><summary><code>frontend/src/components/ImpactTag.tsx</code> (3)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 8 | Tautology |  | Summary restating the component |
| 11 | Decision | impact-tier-display | Null verdict renders nothing, not LOW |
| 16 | Decision | impact-tier-display | Colour is not the only channel |

</details>

<details><summary><code>frontend/src/components/LatestNews.tsx</code> (2)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 15 | Decision | news-sections-layout | Latest section role versus Trending |
| 18 | Decision | layout-alignment | Grid owns spacing for column alignment |

</details>

<details><summary><code>frontend/src/components/Masthead.test.tsx</code> (5)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 7 | Decision | masthead-flicker | Test guards DOM-distinguishable states |
| 17 | Decision | masthead-flicker | Why sr-only copy is needed |
| 41 | Decision | masthead-flicker | Per-letter randomisation avoids unison |
| 53 | Decision | masthead-flicker | Off state has no animation vars |
| 60 | Decision | masthead-flicker | Reduced-motion base colour must be legible |

</details>

<details><summary><code>frontend/src/components/Masthead.tsx</code> (10)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 6 | Tautology |  | Prop doc restating flicker |
| 11 | Tautology |  | Summary restating the component |
| 13 | Decision | masthead-flicker | Masthead as ambient token-spend indicator |
| 17 | Decision | masthead-flicker | Driven by effective state, not toggle |
| 21 | Decision | masthead-flicker | Verified CSS class; avoids JS re-renders |
| 26 | Decision ⚓ | masthead-flicker | useMemo prevents animation restart |
| 31 | Decision ⚓ | masthead-flicker | Negative delay puts letters out of phase |
| 41 | Decision ⚓ | accessible-names | aria-label on span unreliable; sr-only title |
| 50 | Decision ⚓ | masthead-flicker | Black base for reduced-motion legibility |
| 62 | Decision ⚓ | masthead-flicker | Verified NBSP literal prevents wrapping |

</details>

<details><summary><code>frontend/src/components/NewsImage.tsx</code> (5)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 7 | Decision | image-loading-lcp | Exactly one image should set priority |
| 12 | Tautology |  | Summary restating the component |
| 14 | Decision | image-loading-lcp | Third-party URLs limit optimisation options |
| 31 | Decision ⚓ | image-loading-lcp | Verified React 18.3; lowercase attr workaround |
| 33 | Decision ⚓ | image-loading-lcp | Publisher CDNs reject hotlinks by Referer |

</details>

<details><summary><code>frontend/src/components/NewsRiver.tsx</code> (10)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 18 | Tautology |  | Restates the hook name |
| 20 | Decision | news-river-paging | Verified page size 50; spinner floor rationale |
| 26 | Decision | news-river-paging | Deliberate fixed floor; delete, do not tune |
| 46 | Tautology |  | Prop doc restating shownUrls |
| 53 | Decision | news-river-paging | Heading derives from search state |
| 57 | Decision | news-river-paging | Offset paging ends only when DB exhausted |
| 76 | Decision ⚓ | news-river-paging | Trigger margin choice; code uses 120px, not zero |
| 90 | Decision ⚓ | news-river-paging | Sort per page to avoid reordering |
| 96 | Decision | news-river-paging | Search results skip shownUrls dedupe |
| 165 | Decision ⚓ | news-river-paging | Empty only after paging finishes |

</details>

<details><summary><code>frontend/src/components/PinnedTickers.tsx</code> (4)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 26 | Tautology |  | Summary restating the component |
| 28 | Decision | pinned-tickers | Pins are ephemeral, catalogue-wide by design |
| 33 | Decision | pinned-tickers | Unscraped ticker shows dash, not hidden |
| 62 | Decision ⚓ | pinned-tickers | Render from pinned for instant feedback |

</details>

<details><summary><code>frontend/src/components/SearchBar.test.tsx</code> (5)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 53 | Decision | search-filtering | Separate controls allow combination |
| 62 | Decision | search-filtering | Test guards native clear button |
| 77 | Decision | search-filtering | Test guards dropdown searchability |
| 95 | Tautology |  | Explains query choice, trivial test detail |
| 107 | Decision | search-filtering | Empty sector must become null |

</details>

<details><summary><code>frontend/src/components/SearchBar.tsx</code> (8)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 27 | Tautology |  | Summary restating the component |
| 29 | Decision | search-filtering | Why search box no longer jumps to ticker |
| 35 | Decision | search-filtering | All filtering resolved server-side |
| 45 | Tautology |  | Restates the effect |
| 48 | Decision ⚓ | search-filtering | Watchlist filtered locally, not catalogue search |
| 86 | Decision ⚓ | search-filtering | Native clear fires no Enter |
| 97 | Decision ⚓ | accessible-names | Label would rename the chip button |
| 137 | Decision ⚓ | search-filtering | Intent valid but plain spaces collapse in option |

</details>

<details><summary><code>frontend/src/components/TickerStrip.tsx</code> (5)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 13 | Tautology |  | Prop doc restating grading |
| 18 | Tautology |  | Summary restating the component |
| 20 | Decision | ticker-strip-marquee | CSS marquee replaced setInterval re-render |
| 33 | Decision | ticker-strip-marquee | Duration scales with list length |
| 49 | Decision ⚓ | ticker-strip-marquee | Doubled list needed for seamless wrap |

</details>

<details><summary><code>frontend/src/components/TickerTag.tsx</code> (5)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 12 | Tautology |  | Prop doc restating fallbackMove |
| 18 | Tautology |  | Summary restating the component |
| 21 | Decision | ticker-sentiment-display | Chip shows stock average, not article |
| 46 | Decision | accessible-names | Colour never the only channel |
| 55 | Decision ⚓ | accessible-names | sr-only extends name instead of aria-label |

</details>

<details><summary><code>frontend/src/components/Toast.test.tsx</code> (1)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 56 | Decision | toast | Test guards timer reset |

</details>

<details><summary><code>frontend/src/components/Toast.tsx</code> (2)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 7 | Tautology |  | Summary restating the component |
| 10 | Decision | toast | Polite live region rationale |

</details>

<details><summary><code>frontend/src/components/TrendingNews.tsx</code> (10)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 15 | Tautology |  | Example restating the function |
| 28 | Tautology |  | Summary restating the component |
| 30 | Decision | image-loading-lcp | LCP image gets high priority |
| 36 | Decision | trending-news | Skeleton sized to avoid layout shift |
| 56 | Stale |  | Changelog of removed bug, describes old code |
| 60 | Decision | trending-news | Server fallbacks mean empty is genuine |
| 69 | Decision ⚓ | image-loading-lcp | Lead picks first imaged article, not [0] |
| 77 | Decision | image-loading-lcp | Imageless featured cards look broken |
| 88 | Decision | ft-visual-design | Side-by-side lead over stacked hero |
| 139 | Decision ⚓ | image-loading-lcp | Second image may win LCP, not lazy |

</details>

<details><summary><code>frontend/src/components/TrendingTickers.tsx</code> (6)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 20 | Tautology |  | Restates the Metric type |
| 110 | Tautology |  | Summary restating the component |
| 112 | Decision | ticker-sentiment-display | Scope is watchlist; data limits |
| 116 | Decision | layout-alignment | Home pins rail, not this component |
| 126 | Decision ⚓ | ticker-sentiment-display | Separate filter avoids dropping unpriced stocks |
| 179 | Decision | ticker-sentiment-display | Sentiment re-ranks same stocks deliberately |

</details>

<details><summary><code>frontend/src/components/WatchlistWheel.tsx</code> (5)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 9 | Tautology |  | Summary restating the component |
| 11 | Decision | dependency-minimalism | SVG ring replaced Recharts for bundle size |
| 21 | Decision | ft-visual-design | Muted palette since segments are a set |
| 36 | Decision ⚓ | layout-alignment | z-10 because marquee box passes under button |
| 67 | Decision ⚓ | accessible-names | Visible text plus sr-only, not aria-label |

</details>

<details><summary><code>frontend/src/components/graphs/Chart.tsx</code> (5)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 10 | Decision | accessible-names | Plotly SVG has no semantics |
| 16 | Tautology |  | Summary restating the component |
| 18 | Decision ⚓ | chart-rendering | Plotly.react diffing; purge effect isolated |
| 23 | Decision ⚓ | chart-rendering | Reference comparison requires memoised props |
| 34 | Decision ⚓ | chart-rendering | Plotly window listeners leak without purge |

</details>

<details><summary><code>frontend/src/components/graphs/GraphCard.tsx</code> (6)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 4 | Tautology |  | Prop doc restating index |
| 6 | Decision | ft-visual-design | Editorial rule: titles carry no interpretation |
| 8 | Tautology |  | Prop doc restating caveat |
| 14 | Tautology |  | Summary restating the component |
| 16 | Decision | ft-visual-design | FT section grammar over deck cards |
| 21 | Decision | graph-page-layout | Verified seven charts; anchors for direct links |

</details>

<details><summary><code>frontend/src/components/graphs/StockCharts.test.tsx</code> (5)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 15 | Tautology |  | Test-suite header restating what the tests do |
| 17 | Decision | graphs-empty-window | Explains why empty-window cases are realistic and dangerous |
| 24 | Decision | frontend-testing | Why Plotly is mocked in jsdom |
| 72 | Decision | graphs-empty-window | Fixture mirrors real API shape after last scrape |
| 151 | Decision | graphs-chart-semantics | Test guards legend label built from window and bucket |

</details>

<details><summary><code>frontend/src/components/graphs/StockCharts.tsx</code> (5)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 15 | Tautology |  | Lists the charts the exports already name |
| 18 | Decision | graphs-server-side-calc | All arithmetic lives server-side under test |
| 24 | Decision ⚓ | graphs-chart-semantics | Sqrt sizing is deliberate; area tracks count |
| 233 | Decision ⚓ | graphs-chart-semantics | connectgaps on averages deliberate, unlike close line |
| 262 | Decision ⚓ | graphs-chart-semantics | connectgaps on drawdown deliberate |

</details>

<details><summary><code>frontend/src/components/graphs/UniverseCharts.tsx</code> (8)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 10 | Tautology |  | Restates the onSelect prop |
| 15 | Tautology |  | Lists the charts the exports already name |
| 17 | Decision | graphs-chart-semantics | Cross-stock charts deliberately ignore stock filter |
| 33 | Decision ⚓ | plotly-quirks | Ascending sort compensates for Plotly bottom-up y order |
| 58 | Decision | graphs-chart-semantics | Null cells deliberately unshaded to mean no coverage |
| 85 | Decision ⚓ | plotly-quirks | Click via axis label instead of Plotly click event |
| 98 | Decision ⚓ | plotly-quirks | Sort order enables label alternation; Plotly lacks collision avoidance |
| 177 | Decision | sentiment-colour-palette | Why divergence uses sentiment palette not red/green |

</details>

<details><summary><code>frontend/src/components/graphs/theme.ts</code> (9)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 2 | Tautology |  | Title line restating the module |
| 4 | Decision | design-system-ft-theme | Theme rationale and why values duplicate tailwind config |
| 26 | Tautology |  | Restates FILL constant |
| 34 | Tautology |  | Restates the scale stops in the array |
| 36 | Decision | sentiment-colour-palette | Scale anchored at zero for cross-chart consistency |
| 52 | Tautology |  | Restates the config flags |
| 68 | Stale |  | Says axes replace, but code merges xaxis/yaxis with AXIS |
| 85 | Decision | sentiment-colour-palette | Blue/claret for sentiment, red/green reserved for price |
| 90 | Decision | sentiment-colour-palette | Shared fixed axis keeps sentiment charts comparable |

</details>

<details><summary><code>frontend/src/config/api.ts</code> (4)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 2 | Tautology |  | Title line restating module |
| 4 | Decision | local-single-user-backend | No auth because backend is local personal tool |
| 9 | Tautology |  | Restates STALE_TIME |
| 11 | Stale |  | Quotes now refresh every minute server-side, not hourly |

</details>

<details><summary><code>frontend/src/hooks/useAppConfig.ts</code> (4)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 8 | Decision | server-owned-state | AI toggles server-owned to apply to scheduler too |
| 11 | Decision | react-query-caching | Writes PUT response into cache instead of refetch |
| 15 | Decision | server-owned-state | Render from server state so failed write snaps back |
| 25 | Decision | react-query-caching | Infinite staleTime justified by self-written cache |

</details>

<details><summary><code>frontend/src/hooks/useGraphs.ts</code> (2)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 6 | Tautology |  | Title line restating module |
| 8 | Decision | react-query-caching | One-minute cache for graph aggregates |

</details>

<details><summary><code>frontend/src/hooks/useInsights.ts</code> (1)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 13 | Decision | react-query-caching | One request serves gainers and losers |

</details>

<details><summary><code>frontend/src/hooks/useLiveUpdates.ts</code> (3)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 7 | Decision | live-updates-websocket | Regex yields wss for https base |
| 11 | Tautology |  | Summary line restating hook |
| 13 | Decision | live-updates-websocket | Push-invalidate design and reconnect backoff |

</details>

<details><summary><code>frontend/src/hooks/useMoves.ts</code> (2)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 7 | Tautology |  | Summary line restating hook |
| 9 | Decision | null-means-no-data | Cache join; missing symbol shown without fake zero |

</details>

<details><summary><code>frontend/src/hooks/useSectors.ts</code> (2)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 7 | Tautology |  | Title line restating hook |
| 9 | Stale |  | Claims long stale time but uses STALE_TIME.search (30s, shortest) |

</details>

<details><summary><code>frontend/src/hooks/useSentiments.ts</code> (3)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 6 | Tautology |  | Summary line restating hook |
| 8 | Decision | react-query-caching | Reuses movers response, no extra request |
| 11 | Decision | null-means-no-data | Absent score not shown as neutral 0.00 |

</details>

<details><summary><code>frontend/src/hooks/useStockNews.test.ts</code> (4)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 51 | Decision | feed-trending-filtered | Test guards filtered Trending starvation regression |
| 66 | Decision | feed-diversity | Test guards single wire flooding column |
| 87 | Decision | feed-diversity | Test guards per-ticker cap lifted when filtered |
| 100 | Decision | dedup-by-url | Test guards cross-listed story duplication |

</details>

<details><summary><code>frontend/src/hooks/useStockNews.ts</code> (27)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 11 | Tautology |  | Summary line restating the interface |
| 13 | Decision | server-side-filtering | Filtering and sort must be server-side |
| 18 | Decision | server-side-filtering | Symbol filter spans entire news table |
| 20 | Decision | server-side-filtering | Documents server-side match fields |
| 22 | Tautology |  | Restates field name |
| 34 | Decision | feed-search-mode | Search replaces curated sections |
| 43 | Decision | boot-preload | Only default first render may claim preload |
| 45 | Decision ⚓ | boot-preload | Preload hard-codes default query; filtered views must not use it |
| 53 | Tautology |  | Summary line restating dedupeByUrl |
| 55 | Decision ⚓ | dedup-by-url | Dedupe on url because news rows are per article-stock pair |
| 75 | Decision | feed-trending-filtered | Trending defaults starve filtered view |
| 78 | Decision ⚓ | feed-trending-filtered | Explains odd days/perStock values when filtered |
| 93 | Tautology |  | Summary line restating hook |
| 100 | Decision ⚓ | feed-query-keys | Sort and query deliberately omitted from key |
| 107 | Tautology |  | Summary of the constants |
| 109 | Stale |  | River now starts at offset 0, not LATEST_FETCH |
| 116 | Decision | feed-diversity | Recency alone produces bad column |
| 118 | Decision | feed-diversity | Filing-wire flood motivates per-source caps |
| 123 | Decision | feed-diversity | Known limit of caps, with upgrade path to dedup.py |
| 149 | Tautology |  | Summary line restating hook |
| 151 | Decision ⚓ | feed-diversity | Per-symbol cap disabled when filtered to one ticker |
| 173 | Decision | feed-query-keys | Latest ordering intentionally ignores sort |
| 183 | Tautology |  | Summary line restating hook |
| 185 | Decision | news-river-paging | Short page means exhausted under total ordering |
| 188 | Decision ⚓ | news-river-paging | Deliberately starts at offset 0; dedupe at render |
| 197 | Decision ⚓ | feed-query-keys | All filter fields in key to reset paging |
| 214 | Decision ⚓ | news-river-paging | End detection uses raw page, not deduped view |

</details>

<details><summary><code>frontend/src/hooks/useStockSearch.ts</code> (1)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 6 | Tautology |  | Summary restating hook branches |

</details>

<details><summary><code>frontend/src/hooks/useToast.ts</code> (4)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 6 | Tautology |  | Summary line restating hook |
| 8 | Decision | no-extra-dependencies | Why no toast library |
| 12 | Decision | toast-behaviour | Replace rather than stack toasts |
| 25 | Tautology |  | Restates standard timer cleanup effect |

</details>

<details><summary><code>frontend/src/hooks/useWatchlist.ts</code> (5)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 16 | Tautology |  | Title line restating hook |
| 18 | Decision | server-owned-state | Single server source of truth replaced localStorage |
| 22 | Decision ⚓ | server-owned-state | Delayed refetch waits for background backfill |
| 52 | Decision | server-owned-state | Why removal is optimistic |
| 93 | Decision | api-error-contract | Documents 409 meaning for addStock callers |

</details>

<details><summary><code>frontend/src/lib/format.test.ts</code> (1)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 16 | Decision | currency-display | Test guards currency following listing |

</details>

<details><summary><code>frontend/src/lib/format.ts</code> (12)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 1 | Tautology |  | Module title line |
| 10 | Tautology |  | Summary restating function name |
| 12 | Decision | currency-display | Currency varies by listing; backend converts minor units |
| 34 | Tautology |  | Restates formatAge output |
| 47 | Tautology |  | Restates formatAgeLong output |
| 61 | Decision | colour-accessibility | Sign printed so colour not sole channel |
| 69 | Tautology |  | Restates format output |
| 71 | Decision | sentiment-score-display | Raw scale avoids confusion with percent moves |
| 81 | Tautology |  | Restates the ternary ranking |
| 83 | Decision | impact-ranking | Null impact ranks with low deliberately |
| 91 | Tautology |  | Summary restating sort |
| 93 | Decision ⚓ | impact-ranking | Sort per page to avoid scroll jumps |

</details>

<details><summary><code>frontend/src/lib/plotly.ts</code> (4)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 8 | Tautology |  | Summary line restating module |
| 10 | Decision | plotly-custom-build | Why custom Plotly build over plotly.js-dist |
| 15 | Decision | plotly-custom-build | Scatter omitted because core includes it |
| 17 | Decision | plotly-custom-build | Module only reached via lazy route chunk |

</details>

<details><summary><code>frontend/src/lib/router.test.ts</code> (2)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 6 | Decision | frontend-testing | jsdom shares history across tests in a file |
| 58 | Decision | client-router | Test guards modified clicks reaching browser |

</details>

<details><summary><code>frontend/src/lib/router.ts</code> (6)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 4 | Decision | client-router | Two routes justify History API over router lib |
| 6 | Decision | client-router | Why not react-router |
| 10 | Decision | client-router | Server SPA fallback makes hard reloads work |
| 15 | Decision ⚓ | client-router | popstate misses pushState, so custom event needed |
| 42 | Tautology |  | Summary restating linkProps |
| 44 | Decision | client-router | Real anchor kept for accessibility, intercept plain click |

</details>

<details><summary><code>frontend/src/main.tsx</code> (2)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 1 | Decision ⚓ | dev-tooling-react-grab | DEV gate makes import dead code in prod |
| 7 | Decision ⚓ | dev-tooling-react-grab | Placement above imports per package docs |

</details>

<details><summary><code>frontend/src/pages/Graphs.tsx</code> (6)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 25 | Decision ⚓ | utc-dates | Manual parse avoids timezone shift on UTC day strings |
| 44 | Tautology |  | Title line restating component |
| 46 | Decision | graphs-page-layout | Why pickers drive some charts and not others |
| 57 | Decision | graphs-page-layout | Effect waits for watchlist to set default |
| 76 | Decision | graphs-page-layout | Strip reused; actions route home instead of duplicating dialogs |
| 126 | Decision | graphs-empty-window | Data-through date explains empty right edge |

</details>

<details><summary><code>frontend/src/pages/Home.tsx</code> (13)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 26 | Decision | bundle-size | Lazy dialogs kept out of initial bundle |
| 42 | Decision | toast-behaviour | Toast reflects server-confirmed state |
| 58 | Decision | react-query-caching | Shares query keys to reuse cached results |
| 62 | Decision ⚓ | dedup-by-url | Keyed on url, not id |
| 69 | Decision | server-owned-state | Pins deliberately session-only, not persisted |
| 84 | Decision | feed-layout | Filter change resets scroll position |
| 112 | Decision | local-single-user-backend | Load failure means backend down; explain it |
| 125 | Decision | feed-layout | Describes three-column layout intent |
| 129 | Decision ⚓ | feed-layout | 1400px breakpoint chosen deliberately over xl |
| 135 | Decision ⚓ | feed-layout | Explicit grid placement because layouts disagree |
| 139 | Decision | feed-search-mode | Search hides Trending and Latest |
| 177 | Decision ⚓ | feed-layout | Row-span needed for sticky rail |
| 240 | Decision ⚓ | toast-behaviour | Toast rendered in dialog portal; avoid duplicate |

</details>

<details><summary><code>frontend/src/services/api.ts</code> (11)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 4 | Tautology |  | Title line restating module |
| 6 | Decision | local-single-user-backend | No auth; surface server detail messages |
| 19 | Decision | api-error-contract | Maps 409 to already-on-watchlist |
| 24 | Decision | api-error-contract | Maps 503 to missing optional API key |
| 30 | Decision | boot-preload | Documents preload keys from index.html |
| 41 | Tautology |  | Summary restating takeBoot |
| 43 | Decision ⚓ | boot-preload | Preload valid only for matching origin and first render |
| 60 | Decision | boot-preload | Documents boot option |
| 69 | Decision ⚓ | boot-preload | Failed preload falls back to real request |
| 102 | Decision ⚓ | api-error-contract | FastAPI detail may be string or list |
| 108 | Tautology |  | Restates empty catch fallthrough |

</details>

<details><summary><code>frontend/src/services/configApi.test.ts</code> (1)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 52 | Decision | toast-behaviour | Test guards message naming changed flag |

</details>

<details><summary><code>frontend/src/services/configApi.ts</code> (6)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 4 | Tautology |  | Title line restating module |
| 6 | Decision | ai-toggles-config | Requested vs effective flags diverge without key |
| 24 | Decision | ai-toggles-config | Partial update contract |
| 29 | Tautology |  | Summary restating function |
| 31 | Decision | ai-toggles-config | Message from server result; no-key wording |
| 35 | Decision | ai-toggles-config | Reassuring copy when scraping off |

</details>

<details><summary><code>frontend/src/services/insightsApi.ts</code> (2)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 9 | Tautology |  | Summary restating function |
| 11 | Decision ⚓ | boot-preload | Defaults must match index.html preload query |

</details>

<details><summary><code>frontend/src/services/newsApi.test.ts</code> (6)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 24 | Decision | server-side-filtering | Test guards server-side ticker filter |
| 33 | Decision | server-side-filtering | Test: no symbols means backend watchlist |
| 46 | Decision | server-side-filtering | Test guards offset 0 not dropped |
| 61 | Decision | server-side-filtering | Test guards server-side search |
| 78 | Decision | server-side-filtering | Test guards empty q omitted |
| 87 | Decision | server-side-filtering | Test guards trending sector filter |

</details>

<details><summary><code>frontend/src/services/newsApi.ts</code> (6)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 13 | Decision | server-side-filtering | Symbol filter spans whole table server-side |
| 18 | Decision | server-side-filtering | Documents server-side search fields |
| 20 | Decision | server-side-filtering | Documents server-side sector match |
| 31 | Decision | api-schema-mirroring | Mirrors backend _SORTS; verified present |
| 64 | Tautology |  | Summary restating endpoint function |
| 90 | Decision | ai-cost-control | POST because summary spends API tokens |

</details>

<details><summary><code>frontend/src/services/stockApi.ts</code> (1)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 15 | Tautology |  | Summary restating function |

</details>

<details><summary><code>frontend/src/services/watchlistApi.ts</code> (1)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 9 | Decision | server-owned-state | Backend backfill fills feed after add |

</details>

<details><summary><code>frontend/src/types/graphs.ts</code> (18)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 1 | Decision | api-schema-mirroring | Types mirror backend schemas; verified present |
| 3 | Decision | graphs-server-side-calc | Bucket chosen by backend |
| 7 | Tautology |  | Summary line restating interface |
| 9 | Decision | graphs-server-side-calc | Arrays index-aligned; backend owns arithmetic |
| 14 | Tautology |  | Summary line restating interface |
| 16 | Decision ⚓ | graphs-chart-semantics | Candles on own grid since daily OHLC is flat |
| 29 | Decision | graphs-chart-semantics | Lower panel is article count; no volume stored |
| 38 | Tautology |  | Field format doc restating type |
| 40 | Tautology |  | Restates field |
| 46 | Decision | graphs-chart-semantics | Windows exposed so legend is accurate |
| 49 | Tautology |  | Restates field |
| 51 | Decision | null-means-no-data | Null means no coverage, not neutral |
| 57 | Tautology |  | Restates field |
| 60 | Decision | graphs-chart-semantics | Return span narrower than timeframe |
| 66 | Decision | graphs-empty-window | dataThrough vs grid running to today |
| 81 | Decision | graphs-server-side-calc | Documents divergence formula |
| 94 | Tautology |  | Restates constant |
| 104 | Tautology |  | Restates constant |

</details>

<details><summary><code>frontend/src/types/plotly.d.ts</code> (2)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 2 | Tautology |  | Title line restating module |
| 4 | Decision | plotly-custom-build | Why hand-written minimal Plotly types |

</details>

<details><summary><code>frontend/src/types/stock.ts</code> (14)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 1 | Decision | api-schema-mirroring | Types mirror backend schemas |
| 7 | Decision | sector-taxonomy | Yahoo sector semantics, null for funds |
| 9 | Decision | sector-taxonomy | Yahoo industry semantics |
| 11 | Decision | currency-display | Currency from quote, not catalogue guess |
| 13 | Tautology |  | Example values for field |
| 22 | Decision | news-relevance | Defines direct vs related relevance |
| 25 | Tautology |  | Restates type |
| 29 | Decision | news-ids-uuidv7 | UUIDv7 gives chronological sort |
| 34 | Decision | utc-dates | Timestamps always UTC |
| 44 | Decision | null-means-no-data | Null sentiment means unscored |
| 48 | Decision ⚓ | null-means-no-data | Null impact distinct from judged low |
| 53 | Decision | api-schema-mirroring | Field only set on trending endpoint |
| 119 | Decision | sector-taxonomy | Both sector levels offered deliberately |
| 130 | Tautology |  | Section banner |

</details>

<details><summary><code>frontend/tailwind.config.ts</code> (6)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 4 | Tautology |  | Title line |
| 6 | Decision | design-system-ft-theme | Flat theme by construction |
| 15 | Decision | design-system-ft-theme | System fonts, no webfont bytes |
| 23 | Tautology |  | Inline labels restating colour names |
| 35 | Decision ⚓ | colour-accessibility | Darkened green for contrast ratio |
| 41 | Decision | design-system-ft-theme | shadcn tokens remapped to palette |

</details>

<details><summary><code>frontend/vite.config.ts</code> (5)</summary>

| Line | Verdict | Topic | Reason |
|---:|---|---|---|
| 5 | Decision ⚓ | cors-dev-port | Port tied to backend CORS allow-list |
| 16 | Decision ⚓ | vite-plotly-dev-quirks | global shim for Plotly dependency in dev |
| 24 | Decision ⚓ | vite-plotly-dev-quirks | Pre-bundle includes prevent reload loop |
| 39 | Decision | bundle-size | es2020 target rationale |
| 44 | Stale |  | Now two routes and several lazy chunks, not one |

</details>

⚓ = load-bearing: keep a `WORKAROUND: see ADR-NNNN` pointer.
