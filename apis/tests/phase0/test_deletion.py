"""Granular document deletion & sibling shared-entity integrity tests."""

from __future__ import annotations

from knowledgeos.container import Container
from knowledgeos.domain.models import TenantScope


async def test_delete_removes_target_and_preserves_sibling_shared_entity(
    container: Container,
    manifest: list[dict[str, str]],
    fixture_text: dict[str, str],
) -> None:
    rag = container.rag()
    for doc in manifest:
        scope = TenantScope(tenant_id=doc["tenant_id"], workspace_id=doc["workspace_id"])
        await rag.ingest_text(scope, doc["document_id"], fixture_text[doc["document_id"]])

    hr_alpha = TenantScope(tenant_id="ten_alpha", workspace_id="wsp_hr")
    fin_alpha = TenantScope(tenant_id="ten_alpha", workspace_id="wsp_fin")

    res = await rag.delete_document(hr_alpha, "doc_alpha_hr_01")
    assert res.deleted is True
    assert res.verified_clean is True

    after_hr = await rag.query(hr_alpha, "CANARY-ALPHA-HR-9482", mode="hybrid")
    assert "CANARY-ALPHA-HR-9482" not in after_hr.answer
    assert after_hr.insufficient_evidence is True

    after_fin = await rag.query(fin_alpha, "Project Atlas CANARY-ALPHA-FIN-3107", mode="hybrid")
    assert "CANARY-ALPHA-FIN-3107" in after_fin.answer
