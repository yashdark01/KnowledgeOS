"""Concurrency & duplicate-ingestion idempotency tests."""

from __future__ import annotations

import asyncio

from knowledgeos.container import Container
from knowledgeos.domain.models import TenantScope


async def test_concurrent_ingest_and_idempotency(
    container: Container,
    manifest: list[dict[str, str]],
    fixture_text: dict[str, str],
) -> None:
    rag = container.rag()

    async def ingest(doc: dict[str, str]) -> str:
        scope = TenantScope(tenant_id=doc["tenant_id"], workspace_id=doc["workspace_id"])
        res = await rag.ingest_text(scope, doc["document_id"], fixture_text[doc["document_id"]])
        return res.status

    first = await asyncio.gather(*(ingest(d) for d in manifest))
    assert all(s == "indexed" for s in first)

    second = await asyncio.gather(*(ingest(d) for d in manifest))
    assert all(s == "skipped" for s in second)
