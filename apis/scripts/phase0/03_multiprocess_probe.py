"""Probe 03: Concurrent ingestion, idempotency, and read-during-write safety."""

from __future__ import annotations

import asyncio
from typing import Any

from common import load_fixture_text, load_manifest

from knowledgeos.container import Container, build_container
from knowledgeos.domain.models import TenantScope


async def run_probe(container: Container) -> dict[str, Any]:
    rag = container.rag()
    docs = load_manifest()

    async def ingest_one(doc: dict[str, str]) -> str:
        scope = TenantScope(tenant_id=doc["tenant_id"], workspace_id=doc["workspace_id"])
        res = await rag.ingest_text(scope, doc["document_id"], load_fixture_text(doc["file"]))
        return res.status

    async def query_one(doc: dict[str, str]) -> bool:
        scope = TenantScope(tenant_id=doc["tenant_id"], workspace_id=doc["workspace_id"])
        res = await rag.query(scope, "Project Atlas Sentinel", mode="hybrid")
        return res.namespace == scope.namespace

    first_pass = await asyncio.gather(*(ingest_one(d) for d in docs))
    second_pass, queries = await asyncio.gather(
        asyncio.gather(*(ingest_one(d) for d in docs)),
        asyncio.gather(*(query_one(d) for d in docs)),
    )

    idempotent = all(status in {"skipped", "indexed"} for status in second_pass)
    scoped_ok = all(queries)
    return {
        "probe": "03_multiprocess_concurrency",
        "passed": idempotent and scoped_ok,
        "first_pass": first_pass,
        "second_pass": second_pass,
        "scoped_queries_ok": scoped_ok,
    }


if __name__ == "__main__":
    print(asyncio.run(run_probe(build_container())))
