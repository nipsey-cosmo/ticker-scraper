"""Live-update push channel.

One message type: {"type": "changed"}, sent whenever anything was committed to
the database — the scheduler process writing prices or news, a POST from
another tab editing the watchlist. Clients then re-fetch over REST; the socket
only ever says "ask again", it never carries data. That is what makes it
impossible for this channel to serve stale or partial state.

CORS does not apply to WebSockets, so the handshake re-checks Origin against
the same allow-list the REST middleware uses. Clients that send no Origin
(curl, scripts) are as trusted here as they are on any REST endpoint.

The change signal is Postgres LISTEN/NOTIFY, fired by the statement-level
triggers in db/connection.py. Under SQLite this polled `PRAGMA data_version`
every five seconds, because that was the only cross-process change signal
available without standing up a bus. Postgres has a real one, so an update is
now pushed rather than noticed up to five seconds late.

Statement-level triggers plus the coalescing window below are what keep a
refresh that stores 500 articles from becoming 500 socket messages.
"""
from __future__ import annotations

import asyncio
import threading

import psycopg
from fastapi import APIRouter, WebSocket
from starlette.websockets import WebSocketDisconnect

import settings

router = APIRouter(tags=["System"])

CHANNEL = "stocky_changed"

# WORKAROUND: see ADR-0021
_STOP_CHECK_SECONDS = 1.0

# WORKAROUND: see ADR-0021
COALESCE_SECONDS = 2.0


@router.websocket("/ws")
async def live_updates(ws: WebSocket) -> None:
    origin = ws.headers.get("origin")
    if origin is not None and origin not in settings.CORS_ORIGINS:
        await ws.close(code=1008)
        return

    changed = asyncio.Event()
    stop, subscribed = threading.Event(), threading.Event()
    listener = threading.Thread(
        target=_listen,
        args=(asyncio.get_running_loop(), changed, stop, subscribed),
        name="ws-listen",
        daemon=True,
    )
    listener.start()

    # WORKAROUND: see ADR-0021
    await asyncio.to_thread(subscribed.wait, 10.0)
    await ws.accept()

    try:
        while True:
            await changed.wait()
            changed.clear()
            await ws.send_json({"type": "changed"})
            await asyncio.sleep(COALESCE_SECONDS)
    except (WebSocketDisconnect, RuntimeError):
        pass
    finally:
        stop.set()


def _listen(loop, changed: asyncio.Event,
            stop: threading.Event, subscribed: threading.Event) -> None:
    """Wake the socket on every NOTIFY, on its own connection.

    Its own connection because LISTEN is session-scoped and this holds it for
    the life of the socket — borrowing from the request pool would take one out
    of circulation for as long as a browser tab stays open.
    """
    conn = psycopg.connect(settings.DB_DSN, autocommit=True)
    try:
        conn.execute(f"LISTEN {CHANNEL}")
        subscribed.set()
        while not stop.is_set():
            for _ in conn.notifies(timeout=_STOP_CHECK_SECONDS, stop_after=1):
                loop.call_soon_threadsafe(changed.set)
    finally:
        # WORKAROUND: see ADR-0021
        subscribed.set()
        conn.close()
