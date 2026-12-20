"""Live integration smoke tests (skipped in default CI; run with `make test-live`)."""

from __future__ import annotations

import httpx
import pytest

from knowledgeos.adapters.events.redis_pubsub import RedisPubSubEventBus
from knowledgeos.adapters.queue.redis_streams import RedisStreamsQueue
from knowledgeos.adapters.rag.lightrag_store import LightRAGHTTPStore
from knowledgeos.config import Settings
from knowledgeos.domain.events import DomainEvent


@pytest.mark.live
async def test_live_lightrag_auth_and_health() -> None:
    s = Settings()
    base = s.lightrag_base_url.rstrip("/")
    async with httpx.AsyncClient(timeout=10.0) as client:
        assert (await client.get(f"{base}/health")).status_code == 200
        if s.lightrag_api_key:
            assert (await client.get(f"{base}/graph/label/list")).status_code == 403
            ok = await client.get(
                f"{base}/graph/label/list", headers={"X-API-Key": s.lightrag_api_key}
            )
            assert ok.status_code == 200

    store = LightRAGHTTPStore(base_url=s.lightrag_base_url, api_key=s.lightrag_api_key)
    try:
        caps = await store.capabilities()
        assert caps.mode == "http"
    finally:
        await store.aclose()


@pytest.mark.live
async def test_live_redis_streams_and_pubsub() -> None:
    s = Settings()
    q = RedisStreamsQueue(redis_url=s.effective_redis_url, stream="kos:test:smoke")
    eb = RedisPubSubEventBus(redis_url=s.effective_redis_url, channel="kos:test:events")
    try:
        assert await q._client.ping() is True
        assert await eb._client.ping() is True
        await eb.publish_event(
            DomainEvent(
                event_type="smoke.ping",
                tenant_id="ten_smoke",
                workspace_id="ws_smoke",
                trace_id="tr_smoke",
            )
        )
    finally:
        await q._client.aclose()
        await eb.aclose()
