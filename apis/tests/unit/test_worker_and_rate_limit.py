"""Unit tests for the ingestion worker and sliding-window rate limiter."""

from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import AsyncMock

from knowledgeos.api.rate_limit import SlidingWindowRateLimiter
from knowledgeos.config import Settings
from knowledgeos.container import Container, build_container
from knowledgeos.domain.events import MessageEnvelope
from knowledgeos.domain.models import DocumentRecord
from knowledgeos.workers.ingestion import process_one


def _make_doc(doc_id: str = "doc_1", status: str = "queued") -> DocumentRecord:
    now = datetime.now(UTC)
    return DocumentRecord(
        document_id=doc_id,
        tenant_id="ten_a",
        workspace_id="ws_b",
        filename="spec.txt",
        mime_type="text/plain",
        status=status,
        object_key="ten_a/ws_b/doc_1/spec.txt",
        checksum_sha256="abc",
        size_bytes=12,
        created_by="usr_1",
        created_at=now,
        updated_at=now,
    )


def _make_msg(attempt: int = 1) -> MessageEnvelope:
    return MessageEnvelope(
        job_id=f"job_{attempt}",
        job_type="document.ingest",
        tenant_id="ten_a",
        workspace_id="ws_b",
        document_id="doc_1",
        object_key="ten_a/ws_b/doc_1/spec.txt",
        idempotency_key=f"idem_{attempt}",
        trace_id="tr_1",
        attempt=attempt,
    )


def _make_container() -> Container:
    return build_container(
        Settings(
            _env_file=None,  # type: ignore[call-arg]
            repository_provider="in_memory",
            queue_provider="in_memory",
            storage_provider="in_memory",
            rag_mode="stub",
        )
    )


async def test_worker_empty_queue_returns_false() -> None:
    c = _make_container()
    assert await process_one(c) is False
    await c.aclose()


async def test_worker_happy_path_indexes_document() -> None:
    c = _make_container()
    doc = _make_doc()
    await c.repository().create_document_record(doc)
    await c.storage().put(doc.object_key, b"Important architecture fact", content_type="text/plain")
    await c.queue().publish(_make_msg())

    assert await process_one(c) is True
    saved = await c.repository().get_document_record(doc.document_id)
    assert saved is not None and saved.status == "indexed"
    await c.aclose()


async def test_worker_skips_deleted_document() -> None:
    c = _make_container()
    doc = _make_doc(status="deleted")
    await c.repository().create_document_record(doc)
    await c.queue().publish(_make_msg())

    assert await process_one(c) is True
    assert await process_one(c) is False
    await c.aclose()


async def test_worker_retries_then_sends_to_dlq() -> None:
    c = _make_container()
    doc = _make_doc()
    await c.repository().create_document_record(doc)
    # Missing object in storage triggers error on extract/get
    await c.queue().publish(_make_msg(attempt=0))

    assert await process_one(c) is True
    after_retry = await c.repository().get_document_record(doc.document_id)
    assert after_retry is not None and after_retry.status == "retry_wait"

    # Attempt >= 3 routes to DLQ and marks failed
    nack_spy = AsyncMock(wraps=c.queue().nack_to_dlq)
    c.queue().nack_to_dlq = nack_spy  # type: ignore[method-assign]
    while await process_one(c):
        pass
    final = await c.repository().get_document_record(doc.document_id)
    assert final is not None and final.status == "failed"
    assert nack_spy.call_count == 1
    await c.aclose()


def test_rate_limiter_window_and_pruning() -> None:
    limiter = SlidingWindowRateLimiter(prune_interval=100)
    assert limiter.check("ip:a", limit=2, window_seconds=60)[0] is True
    assert limiter.check("ip:a", limit=2, window_seconds=60)[0] is True
    allowed, retry = limiter.check("ip:a", limit=2, window_seconds=60)
    assert allowed is False and retry >= 1

    # Different bucket is independent
    assert limiter.check("ip:b", limit=1, window_seconds=60)[0] is True

    # Pruning removes buckets older than window
    pruned = limiter.prune(now=1e12, window_seconds=60)
    assert pruned == 2
    assert len(limiter._buckets) == 0
