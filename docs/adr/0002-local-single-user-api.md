# ADR-0002: The API is a local, single-user service

- Status: accepted
- Date: 2026-12-05
- Code: `backend/settings.py` (`HOST`, `CORS_ORIGINS`)

## Context

Stocky is a personal tool with no authentication. Anything that can reach the
API can read and change the watchlist.

## Decision

- **Loopback only.** `HOST` defaults to `127.0.0.1`, so the API is not reachable
  from the network. Override `STOCKY_HOST` deliberately, never by default.
- **Explicit CORS allow-list, never `*`.** Browsers reject `*` plus credentials
  anyway, and a wildcard on an unauthenticated local API lets any page you
  visit read your watchlist.
- **The allow-list includes the production preview port (4173,
  `npm run serve`).** Without it, a build measured against the real bundle
  silently renders empty.

## Consequences

- Binding to `0.0.0.0` or adding `*` to `CORS_ORIGINS` is a security change,
  not a convenience fix.
- Removing 4173 from the list looks like cleanup and breaks the preview build
  with no error.
