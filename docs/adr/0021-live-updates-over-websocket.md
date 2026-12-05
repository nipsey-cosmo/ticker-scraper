# ADR-0021: Live updates over WebSocket

- Status: accepted
- Date: 2026-12-05
- Code: `backend/routes/ws.py` (`live_updates`, `_listen`, `_STOP_CHECK_SECONDS`, `COALESCE_SECONDS`), `backend/tests/test_ws.py` (`test_pushes_on_db_change`, `test_many_rows_in_one_statement_notify_once`), `frontend/src/hooks/useLiveUpdates.ts` (`useLiveUpdates`, `WS_URL`)

## Context

Data changes when the scheduler refreshes or when the watchlist is edited in
another tab. The frontend should show it without polling, and the writer
should not need to know that `/ws` exists. A refresh commits many statements
across several minutes of scraping. The backend runs under uvicorn, which on
Windows uses the ProactorEventLoop by default.

## Decision

### One message means "something changed"; the client refetches over REST

The backend sends one message whenever anything was committed to its database
(scheduler refresh, watchlist edit in another tab). Every query is then stale,
and react-query refetches whatever is on screen over REST (`useLiveUpdates`).
The message is just `{"type": "changed"}`; it carries no data.

A database trigger is what delivers the change: a commit on any other
connection must reach the socket, and the trigger makes that true without the
writer knowing `/ws` exists (`test_pushes_on_db_change`). Many rows in one
statement notify once (`test_many_rows_in_one_statement_notify_once`; the
listener does a round trip, `SELECT 1`, so notifications are read).

### Bursts are coalesced, leading edge (`COALESCE_SECONDS`)

The client gains nothing from a second message in the same breath: the first
one already invalidated every query. So a burst is flattened to one message
per window (`COALESCE_SECONDS = 2.0`). It is leading edge, so an isolated
change still arrives immediately and only a storm is throttled.

### The listener is a sync connection on a thread (`_listen`, `_STOP_CHECK_SECONDS`)

The listener is a sync connection on a thread rather than psycopg's async API,
because psycopg refuses to run async on Windows' ProactorEventLoop, which is
exactly what uvicorn uses here by default. Threading it sidesteps the
event-loop policy entirely instead of forcing a global change on the whole app
to suit one endpoint.

`stop_after` returns the moment a notification lands, so the push stays
immediate. The timeout (`_STOP_CHECK_SECONDS = 1.0`) only bounds how long an
*idle* wait runs before rechecking whether the socket has gone away.

`_listen` sets `subscribed` in its `finally` as well: never leave the
handshake blocked on a failed connect.

### Subscribe before the handshake completes (`live_updates`)

The listener is subscribed *before* the handshake completes, not after. The
other order leaves a gap in which the client believes it is connected while
the server is not yet listening, and anything committed inside that gap is
missed with no later message to correct it.

### Client: URL and reconnection (`useLiveUpdates.ts`)

`WS_URL` is `ws://` against a plain-HTTP base, and `wss://` automatically once
the API is HTTPS. The hook reconnects with capped backoff so a backend restart
heals itself.

## Consequences

- Switching `_listen` to psycopg's async API breaks `/ws` on Windows under
  uvicorn's default loop; fixing that by changing the global event-loop policy
  changes the whole app to suit one endpoint.
- Moving the subscribe after `ws.accept()` reopens the gap where commits are
  silently missed.
- Dropping the `subscribed.set()` in `_listen`'s `finally` leaves the handshake
  waiting on a connect that already failed (up to the 10s `subscribed.wait`
  in `live_updates`).
- Removing the coalescing sends a message per statement during a refresh, each
  triggering a full refetch; making it trailing-edge delays isolated changes.
- Known limits (ponytail):
  - One thread per open socket. Fine for a single-user tool with a handful of
    tabs; share one listener across sockets if that ever stops being true.
  - A silently vanished client is only noticed at the next send or uvicorn's
    ws ping (20s default); add a reader task if that ever matters.
