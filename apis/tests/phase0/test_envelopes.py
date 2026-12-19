"""Tests for broker-agnostic JSON queue and domain event envelopes."""

from __future__ import annotations

import json

from knowledgeos.container import Container
from knowledgeos.domain.events import DomainEvent, MessageEnvelope


async def test_queue_and_event_envelopes_roundtrip(container: Container) -> None:
    msg = MessageEnvelope(
        job_type="document.ingest",
        tenant_id="ten_alpha",
        workspace_id="wsp_hr",
        document_id="doc_01",
        object_key="ten_alpha/wsp_hr/doc_01.pdf",
        idempotency_key="sha256:deadbeef",
    )
    serialized = msg.model_dump_json()
    decoded = MessageEnvelope.model_validate(json.loads(serialized))
    assert decoded.job_id == msg.job_id
    assert decoded.idempotency_key == "sha256:deadbeef"

    q = container.queue()
    job_id = await q.publish(msg)
    received = await q.receive(max_messages=1)
    assert len(received) == 1 and received[0].job_id == job_id
    await q.ack(job_id)

    evt = DomainEvent(
        event_type="document.indexed",
        tenant_id="ten_alpha",
        workspace_id="wsp_hr",
        data={"document_id": "doc_01"},
    )
    await container.events().publish_event(evt)
