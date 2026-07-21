"""Tenant-scoped notifications — SSE stream + JSON recent-poll fallback.

Signed-in users get their own org's events only. Anonymous callers get the
default OMEGA REFINERY tenant's events, matching the read-side contract."""
from __future__ import annotations
import asyncio
import json
from typing import AsyncIterator, Optional

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from ..database import get_db
from ..services import notifications
from ..services.auth import (
    TenantContext, context_from_payload, decode_token, get_current_user_optional,
)
from ..services.tenant_query import tenant_ids

router = APIRouter(prefix="/api/notifications", tags=["notifications"])


@router.get("/recent")
def recent(
    tenant: TenantContext | None = Depends(get_current_user_optional),
    limit: int = 20,
):
    """Fetch the most recent events synchronously — useful for a first
    render before the SSE connection is up, or as a fallback where EventSource
    isn't available."""
    org_id, _ = tenant_ids(tenant)
    limit = max(1, min(100, int(limit)))
    return {"items": notifications.recent(org_id, limit=limit)}


@router.get("/stream")
async def stream(
    request: Request,
    tenant: TenantContext | None = Depends(get_current_user_optional),
    token: Optional[str] = None,
):
    """Server-Sent Events stream. EventSource can't set Authorization
    headers in browsers, so we also accept ?token= for auth. Backfills a
    small history buffer on connect."""
    resolved = tenant
    if not resolved and token:
        # Fall back to a ?token= query param when the browser can't set an
        # Authorization header on EventSource.
        try:
            resolved = context_from_payload(decode_token(token, expected_type="access"))
        except Exception:
            resolved = None

    org_id, _ = tenant_ids(resolved)

    async def event_gen() -> AsyncIterator[bytes]:
        # Retry hint keeps the browser reconnecting quickly on brief drops.
        yield b"retry: 5000\n\n"
        async for msg in notifications.subscribe(org_id, backlog=10):
            if await request.is_disconnected():
                return
            data = json.dumps(msg, default=str)
            yield f"id: {msg['id']}\nevent: {msg['event']}\ndata: {data}\n\n".encode()
            # Heartbeat every ~5 messages to keep intermediate proxies happy
            # (nginx buffers small SSE otherwise).
        yield b""

    async def wrapped() -> AsyncIterator[bytes]:
        """Wrap the subscribe loop with a periodic heartbeat comment so idle
        connections stay open through Cloudflare/nginx which drop >30s silence."""
        queue: asyncio.Queue[bytes] = asyncio.Queue(maxsize=64)

        async def pump():
            try:
                async for chunk in event_gen():
                    await queue.put(chunk)
            finally:
                await queue.put(b"")  # sentinel

        pump_task = asyncio.create_task(pump())
        try:
            while True:
                try:
                    chunk = await asyncio.wait_for(queue.get(), timeout=20.0)
                except asyncio.TimeoutError:
                    yield b": heartbeat\n\n"
                    continue
                if not chunk:
                    return
                yield chunk
        finally:
            pump_task.cancel()

    return StreamingResponse(
        wrapped(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # nginx
        },
    )
