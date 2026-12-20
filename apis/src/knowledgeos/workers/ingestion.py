"""Standalone async ingestion worker consuming from `container.queue()`.

Works identically across InMemoryQueue (tests), Redis Streams (local/ElastiCache),
and AWS SQS (`USE_AWS_SQS=true`) with graceful SIGTERM shutdown and DLQ routing.
"""

from __future__ import annotations

import asyncio
import signal
from datetime import UTC, datetime

from knowledgeos.config import Settings
from knowledgeos.container import Container, build_container
from knowledgeos.domain.models import TenantScope

_MAX_RETRIES = 3


async def process_one(container: Container) -> bool:
    queue = container.queue()
    repo = container.repository()
    storage = container.storage()
    ocr = container.ocr()
    rag = container.rag()

    batch = await queue.receive(max_messages=1)
    if not batch:
        return False

    msg = batch[0]
    doc = await repo.get_document_record(msg.document_id)
    if doc is None or doc.status == "deleted":
        await queue.ack(msg.job_id)
        return True

    try:
        raw = await storage.get(msg.object_key)
        extracted = await ocr.extract(raw, mime_type=doc.mime_type, filename=doc.filename)
        scope = TenantScope(
            tenant_id=msg.tenant_id, workspace_id=msg.workspace_id, trace_id=msg.trace_id
        )
        await rag.ingest_text(scope, doc.document_id, extracted.text, {"filename": doc.filename})
        updated = doc.model_copy(
            update={"status": "indexed", "error_message": "", "updated_at": datetime.now(UTC)}
        )
        await repo.update_document_record(updated)
        await queue.ack(msg.job_id)
    except Exception as exc:
        if msg.attempt >= _MAX_RETRIES:
            failed = doc.model_copy(
                update={
                    "status": "failed",
                    "error_message": str(exc)[:300],
                    "updated_at": datetime.now(UTC),
                }
            )
            await repo.update_document_record(failed)
            await queue.nack_to_dlq(msg, reason=str(exc)[:300])
        else:
            retrying = doc.model_copy(
                update={
                    "status": "retry_wait",
                    "error_message": str(exc)[:300],
                    "updated_at": datetime.now(UTC),
                }
            )
            await repo.update_document_record(retrying)
            await queue.publish(msg.model_copy(update={"attempt": msg.attempt + 1}))
            await queue.ack(msg.job_id)
    return True


async def run_worker() -> None:
    container = build_container(Settings())
    stop_event = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, stop_event.set)
    try:
        while not stop_event.is_set():
            did_work = await process_one(container)
            if not did_work:
                await asyncio.sleep(0.5)
    finally:
        await container.aclose()


if __name__ == "__main__":
    asyncio.run(run_worker())
