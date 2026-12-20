"""Unit tests for Queue, EventBus, and LightRAG HTTP adapters."""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, patch

import httpx
import pytest

from knowledgeos.adapters.events.aws_eventbridge import AWSEventBridgeBus
from knowledgeos.adapters.events.aws_sns import AWSSNSEventBus
from knowledgeos.adapters.events.log_bus import LogEventBus
from knowledgeos.adapters.events.redis_pubsub import RedisPubSubEventBus
from knowledgeos.adapters.queue.aws_sqs import AWSSQSQueue
from knowledgeos.adapters.queue.in_memory import InMemoryQueue
from knowledgeos.adapters.queue.redis_streams import RedisStreamsQueue
from knowledgeos.adapters.rag.lightrag_store import LightRAGHTTPStore
from knowledgeos.domain.errors import AdapterTimeoutError, ProviderNotConfiguredError
from knowledgeos.domain.events import DomainEvent, MessageEnvelope
from knowledgeos.domain.models import TenantScope


def _msg() -> MessageEnvelope:
    return MessageEnvelope(
        job_id="job_1",
        job_type="document.ingest",
        tenant_id="ten_a",
        workspace_id="ws_b",
        document_id="doc_1",
        object_key="ten_a/ws_b/doc_1/f.txt",
        idempotency_key="idem_1",
        trace_id="tr_1",
    )


async def test_in_memory_queue_lifecycle() -> None:
    q = InMemoryQueue()
    m = _msg()
    assert await q.publish(m) == "job_1"
    batch = await q.receive(max_messages=2)
    assert len(batch) == 1 and batch[0].job_id == "job_1"
    await q.ack(m.job_id)
    assert await q.receive() == []
    await q.nack_to_dlq(m, reason="boom")


async def test_redis_streams_and_pubsub_mocked() -> None:
    fake_redis = AsyncMock()
    fake_redis.xgroup_create.side_effect = Exception("BUSYGROUP Consumer Group name already exists")
    m = _msg()
    fake_redis.xreadgroup.return_value = [
        ("kos:ingestion", [("1-0", {"envelope": m.model_dump_json()})])
    ]

    with patch("redis.asyncio.from_url", return_value=fake_redis):
        q = RedisStreamsQueue(redis_url="redis://127.0.0.1:6379/0")
        assert await q.publish(m) == "job_1"
        got = await q.receive(max_messages=1)
        assert len(got) == 1 and got[0].document_id == "doc_1"
        await q.ack("job_1")
        fake_redis.xack.assert_awaited_once()
        await q.nack_to_dlq(m, reason="err")

        eb = RedisPubSubEventBus(redis_url="redis://127.0.0.1:6379/0")
        await eb.publish_event(
            DomainEvent(event_type="x", tenant_id="ten_a", workspace_id="ws_b", trace_id="tr_1")
        )
        fake_redis.publish.assert_awaited_once()
        await eb.aclose()


async def test_log_and_aws_queue_event_adapters_guards() -> None:
    log_bus = LogEventBus()
    await log_bus.publish_event(
        DomainEvent(event_type="ping", tenant_id="ten_a", workspace_id="ws_b", trace_id="tr_1")
    )

    with pytest.raises(ProviderNotConfiguredError):
        AWSSQSQueue(queue_url="")
    with pytest.raises(ProviderNotConfiguredError):
        AWSSNSEventBus(topic_arn="")
    with pytest.raises(ProviderNotConfiguredError):
        AWSEventBridgeBus(bus_name="")
    with pytest.raises(ProviderNotConfiguredError):
        RedisStreamsQueue(redis_url="")
    with pytest.raises(ProviderNotConfiguredError):
        RedisPubSubEventBus(redis_url="")

    sns = AWSSNSEventBus(topic_arn="arn:aws:sns:us-east-1:123:kos")
    with pytest.raises(NotImplementedError):
        await sns.publish_event(
            DomainEvent(event_type="ok", tenant_id="ten_a", workspace_id="ws_b", trace_id="tr_1")
        )


async def test_lightrag_http_store_mock_transport() -> None:
    with pytest.raises(ProviderNotConfiguredError):
        LightRAGHTTPStore(base_url="")

    seen_headers: dict[str, str] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen_headers.update(dict(request.headers))
        if request.url.path == "/health":
            return httpx.Response(200, json={"version": "1.5.8", "workspace": "default"})
        if request.url.path == "/documents/text":
            return httpx.Response(200, json={"status": "success"})
        if request.url.path == "/query":
            body = json.loads(request.content.decode("utf-8"))
            assert body["mode"] in {"naive", "global", "hybrid"}
            return httpx.Response(200, json={"response": "Grounded answer"})
        return httpx.Response(200, json={"status": "ok"})

    store = LightRAGHTTPStore(base_url="http://lightrag:9621", api_key="secret-key")
    store._client = httpx.AsyncClient(
        base_url="http://lightrag:9621",
        headers={"X-API-Key": "secret-key", "Content-Type": "application/json"},
        transport=httpx.MockTransport(handler),
    )
    caps = await store.capabilities()
    assert caps.version == "1.5.8"
    assert seen_headers.get("x-api-key") == "secret-key"

    scope = TenantScope(tenant_id="ten_a", workspace_id="ws_b", trace_id="tr_1")
    ing = await store.ingest_text(scope, "doc_1", "body", {"filename": "a.txt"})
    assert ing.status == "indexed"

    res = await store.query(scope, "what?", mode="hybrid")
    assert "Grounded answer" in res.answer

    # Timeout maps to AdapterTimeoutError
    def timeout_handler(_request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timeout")

    store._client = httpx.AsyncClient(
        base_url="http://lightrag:9621", transport=httpx.MockTransport(timeout_handler)
    )
    with pytest.raises(AdapterTimeoutError):
        await store.capabilities()
    await store.aclose()
