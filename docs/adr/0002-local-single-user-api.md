# ADR-0002: The API is a local, single-user service

- Status: accepted
- Date: 2026-12-05
- Code: `backend/settings.py` (`HOST`, `CORS_ORIGINS`), `backend/main.py` (`lifespan`), `frontend/vite.config.ts` (`server.port`), `frontend/src/config/api.ts` (`API_BASE_URL`), `frontend/src/services/api.ts` (`apiFetch`), `frontend/src/pages/Home.tsx` (`Home` error banner)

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

### No credentials anywhere

There are no cookies or auth headers to send, so CORS credentials stay off
(`backend/main.py` `lifespan`). The frontend has one base URL and no keys or
auth headers (`frontend/src/config/api.ts` `API_BASE_URL`): the backend is a
local personal tool with no accounts. Override with `VITE_API_URL` if you ever
run it elsewhere. `frontend/src/services/api.ts` `apiFetch` sends no auth
headers; errors carry the server's `detail` message so the UI can show why
something failed rather than a bare status code.

### The dev port is fixed

`frontend/vite.config.ts` `server.port` is load-bearing: the backend's CORS
allow-list names 3000 (alongside Vite's default 5173 and the preview port
4173).

### A failed load means the backend is down

Because the API is local, a failed watchlist load almost always means the
backend isn't running. `frontend/src/pages/Home.tsx` says so in its error
banner rather than showing an empty page.

## Consequences

- Binding to `0.0.0.0` or adding `*` to `CORS_ORIGINS` is a security change,
  not a convenience fix.
- Removing 4173 from the list looks like cleanup and breaks the preview build
  with no error.
- Changing `server.port` in `vite.config.ts` away from 3000 without adding the
  new port to `CORS_ORIGINS` breaks the dev frontend the same way: every
  request is blocked by CORS.
