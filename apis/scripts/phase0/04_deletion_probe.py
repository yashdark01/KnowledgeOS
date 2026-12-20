"""Probe 04: Granular document deletion & shared-entity integrity check."""

from __future__ import annotations

import asyncio
from typing import Any

from common import load_fixture_text, load_manifest

from knowledgeos.container import Container, build_container
from knowledgeos.domain.models import TenantScope


async def run_probe(container: Container) -> dict[str, Any]:
    rag = container.rag()
    docs = load_manifest()

    for doc in docs:
        scope = TenantScope(tenant_id=doc["tenant_id"], workspace_id=doc["workspace_id"])
        await rag.ingest_text(scope, doc["document_id"], load_fixture_text(doc["file"]))

    hr_alpha = TenantScope(tenant_id="ten_alpha", workspace_id="wsp_hr")
    fin_alpha = TenantScope(tenant_id="ten_alpha", workspace_id="wsp_fin")

    delete_res = await rag.delete_document(hr_alpha, "doc_alpha_hr_01")
    after_hr = await rag.query(hr_alpha, "CANARY-ALPHA-HR-9482", mode="hybrid")
    after_fin = await rag.query(fin_alpha, "Project Atlas CANARY-ALPHA-FIN-3107", mode="hybrid")

    ghost_found = "CANARY-ALPHA-HR-9482" in after_hr.answer
    sibling_intact = "CANARY-ALPHA-FIN-3107" in after_fin.answer

    return {
        "probe": "04_deletion",
        "passed": delete_res.deleted and not ghost_found and sibling_intact,
        "delete_result": delete_res.model_dump(),
        "ghost_found": ghost_found,
        "sibling_intact": sibling_intact,
    }


if __name__ == "__main__":
    print(asyncio.run(run_probe(build_container())))
