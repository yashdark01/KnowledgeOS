"""Automated zero-leak cross-tenant & cross-workspace isolation tests."""

from __future__ import annotations

from knowledgeos.container import Container
from knowledgeos.domain.models import RetrievalMode, TenantScope


async def test_zero_cross_tenant_and_cross_workspace_leaks(
    container: Container,
    manifest: list[dict[str, str]],
    fixture_text: dict[str, str],
) -> None:
    rag = container.rag()
    for doc in manifest:
        scope = TenantScope(tenant_id=doc["tenant_id"], workspace_id=doc["workspace_id"])
        await rag.ingest_text(scope, doc["document_id"], fixture_text[doc["document_id"]])

    modes: tuple[RetrievalMode, ...] = ("vector", "graph", "hybrid")
    for target in manifest:
        scope = TenantScope(tenant_id=target["tenant_id"], workspace_id=target["workspace_id"])
        for other in manifest:
            if other["document_id"] == target["document_id"]:
                continue
            for mode in modes:
                res = await rag.query(scope, other["canary"], mode=mode)
                assert other["canary"] not in res.answer
                assert res.insufficient_evidence is True
