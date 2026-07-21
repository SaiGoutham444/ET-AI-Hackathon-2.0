"""In-process pub/sub for tenant-scoped notifications.

Not a real message broker — we just keep a small ring buffer of recent events
per org_id and a set of asyncio.Queue subscribers per org. Anything the app
publishes fans out to that org's subscribers only.

This is fine for the single-process deployment we ship. For horizontal
scaling later, swap the store + fan-out for Redis pub/sub without changing
the publish() / subscribe() call sites."""
from __future__ import annotations
import asyncio
import time
from collections import defaultdict, deque
from typing import Any, AsyncIterator

# ── in-process state ──────────────────────────────────────────────────

_MAX_HISTORY = 100
_history: dict[int, deque[dict]] = defaultdict(lambda: deque(maxlen=_MAX_HISTORY))
_subscribers: dict[int, set[asyncio.Queue[dict]]] = defaultdict(set)
_next_id = 1


def publish(org_id: int, event: str, payload: Any) -> dict:
    """Record + fan-out an event for a single org. Safe to call from sync code —
    subscribers are asyncio.Queue.put_nowait so we never block a request."""
    global _next_id
    msg = {
        "id": _next_id,
        "org_id": org_id,
        "event": event,
        "payload": payload,
        "ts": time.time(),
    }
    _next_id += 1
    _history[org_id].append(msg)
    for q in list(_subscribers.get(org_id, ())):
        try:
            q.put_nowait(msg)
        except asyncio.QueueFull:
            pass  # drop for slow subscriber; they'll resync from history
    return msg


def recent(org_id: int, limit: int = 20) -> list[dict]:
    return list(_history.get(org_id, ()))[-limit:]


async def subscribe(org_id: int, backlog: int = 5) -> AsyncIterator[dict]:
    """Async iterator yielding events for the given org. Starts with a backlog
    of recent events so a late subscriber isn't blind to what happened while
    it was reconnecting."""
    q: asyncio.Queue[dict] = asyncio.Queue(maxsize=256)
    _subscribers[org_id].add(q)
    try:
        for m in list(_history.get(org_id, ()))[-backlog:]:
            yield m
        while True:
            yield await q.get()
    finally:
        _subscribers[org_id].discard(q)
