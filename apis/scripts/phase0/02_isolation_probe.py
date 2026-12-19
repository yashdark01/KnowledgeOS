"""Probe 02: Zero-leak cross-tenant & cross-workspace canary isolation test."""

from __future__ import annotations

import asyncio
from typing import Any

from common import load_fixture_text, load_manifest

from knowledgeos.container import Container, build_container
from knowledgeos.domain.models import RetrievalMode, TenantScope


async def run_probe(container: Container) -> dict[str, Any]:
    rag = container.rag()
    docs = load_manifest()

    for doc in docs:
        scope = TenantScope(tenant_id=doc["tenant_id"], workspace_id=doc["workspace_id"])
        await rag.ingest_text(scope, doc["document_id"], load_fixture_text(doc["file"]))

    leaks: list[str] = []
    modes: tuple[RetrievalMode, ...] = ("vector", "graph", "hybrid")

    for target in docs:
        target_scope = TenantScope(
            tenant_id=target["tenant_id"], workspace_id=target["workspace_id"]
        )
        other_docs = [d for d in docs if d["document_id"] != target["document_id"]]

        # Query checks across all retrieval modes
        for other in other_docs:
            for mode in modes:
                res = await rag.query(target_scope, other["canary"], mode=mode)
                if other["canary"] in res.answer:
                    leaks.append(
                        f"QUERY_LEAK({mode}): {target_scope.namespace} saw {other['canary']}"
                    )

        # Direct store inspection check
        inspection = await rag.inspect_store_keys(target_scope)
        joined = " ".join(inspection.snippet_samples)
        for other in other_docs:
            if other["canary"] in joined:
                leaks.append(f"STORE_LEAK: {target_scope.namespace} contains {other['canary']}")

    return {
        "probe": "02_isolation",
        "passed": len(leaks) == 0,
        "leaks": leaks,
        "documents_tested": len(docs),
    }


if __name__ == "__main__":
    print(asyncio.run(run_probe(build_container())))
