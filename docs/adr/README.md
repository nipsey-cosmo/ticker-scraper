# Architecture Decision Records

One file per decision: `NNNN-short-title.md`, numbered in order, never renumbered.
Copy `template.md` to start one.

Code comments are not where decisions live (see [ADR-0001](0001-comment-policy.md)).
When a decision is load-bearing for a specific line of code, that line keeps a
one-line pointer: `# WORKAROUND: see ADR-0007` (or `// ...` in TypeScript).

## Index

| ADR | Decision |
|---|---|
| [ADR-0001](0001-comment-policy.md) | Comments are a ratchet, decisions live in ADRs |
| [ADR-0002](0002-local-single-user-api.md) | The API is a local, single-user service |
| [ADR-0003](0003-refresh-cadences.md) | Refresh cadences and per-refresh fetch limits |
| [ADR-0004](0004-optional-ml-extras.md) | Heavy ML is opt-in; the semantic dedup threshold is deliberately high |
| [ADR-0005](0005-scraper-identity.md) | How the scraper presents itself (TLS fingerprint, SEC contact) |
| [ADR-0006](0006-configuration-defaults.md) | Configuration defaults and what must stay overridable |
| [ADR-0007](0007-http-client.md) | HTTP client: rate limiting, caching, retries, failure containment |
| [ADR-0008](0008-news-sources.md) | News sources: routing, lanes and per-source quirks |
| [ADR-0009](0009-sec-edgar.md) | SEC EDGAR filings source |
| [ADR-0010](0010-dedup-relevance-source-ranking.md) | Dedup, relevance and source ranking |
| [ADR-0011](0011-timestamps-and-sessions.md) | Timestamps, time zones and market sessions |
| [ADR-0012](0012-price-sources.md) | Price sources, history and splits |
| [ADR-0013](0013-live-price-stream.md) | Live price stream |
| [ADR-0014](0014-minor-unit-currencies.md) | Minor-unit currencies (pence, cents) |
| [ADR-0015](0015-symbols-catalogue-search.md) | Symbols, catalogue and search |
| [ADR-0016](0016-event-detection-move-attribution.md) | Event detection and move attribution |
| [ADR-0017](0017-sentiment-scoring-display.md) | Sentiment scoring and display |
| [ADR-0018](0018-llm-usage-ai-toggles-impact-grading.md) | LLM usage, AI toggles and impact grading |
| [ADR-0019](0019-database-schema-storage.md) | Database schema and storage |
| [ADR-0020](0020-api-contract-and-response-semantics.md) | API contract and response semantics |
| [ADR-0021](0021-live-updates-over-websocket.md) | Live updates over WebSocket |
| [ADR-0022](0022-frontend-data-fetching-and-the-news-feed.md) | Frontend data fetching and the news feed |
| [ADR-0023](0023-frontend-routing-bundle-and-build.md) | Frontend routing, bundle and build |
| [ADR-0024](0024-charts.md) | Charts |
| [ADR-0025](0025-visual-design-layout-and-loading.md) | Visual design, layout and loading |
| [ADR-0026](0026-accessibility-and-ui-components.md) | Accessibility and UI components |
| [ADR-0027](0027-testing-conventions.md) | Testing conventions |
| [ADR-0028](0028-live-canary.md) | A nightly live canary |
