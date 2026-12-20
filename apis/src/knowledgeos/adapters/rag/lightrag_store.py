"""Sole KnowledgeOS adapter communicating with LightRAG.

Supports two modes behind the same `RAGStore` port:
- `stub`: Deterministic in-memory namespace-isolated store for zero-cost CI
  and probe verification (tracks chunks + entities per namespace).
- `http`: Talks to the dedicated `lightrag` Docker container over HTTP
  (`http://127.0.0.1:9621` locally, `http://lightrag:9621` inside knowledgeos-net).
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from typing import Any

import httpx

from knowledgeos.domain.errors import AdapterTimeoutError, ProviderNotConfiguredError
from knowledgeos.domain.models import (
    CapabilityReport,
    Citation,
    DeleteResult,
    IngestResult,
    QueryResult,
    RetrievalMode,
    StoreInspection,
    TenantScope,
)


@dataclass
class _StubNamespaceData:
    documents: dict[str, str] = field(default_factory=dict)
    entities: dict[str, set[str]] = field(default_factory=dict)


class StubLightRAGStore:
    """Namespace-isolated reference implementation for offline Phase 0 tests."""

    def __init__(self) -> None:
        self._namespaces: dict[str, _StubNamespaceData] = {}
        self._lock = asyncio.Lock()

    async def capabilities(self) -> CapabilityReport:
        return CapabilityReport(
            adapter="StubLightRAGStore",
            mode="stub",
            version="0.1.0-stub",
            supported_modes=["vector", "graph", "hybrid"],
            supports_namespace_isolation=True,
            supports_granular_delete=True,
        )

    @staticmethod
    def _extract_entities(text: str) -> set[str]:
        entities: set[str] = set()
        for line in text.splitlines():
            if line.lower().startswith("entity:"):
                val = line.split(":", 1)[1].strip()
                if val:
                    entities.add(val)
        return entities

    async def ingest_text(
        self,
        scope: TenantScope,
        document_id: str,
        text: str,
        metadata: dict[str, Any] | None = None,
    ) -> IngestResult:
        ns = scope.namespace
        async with self._lock:
            store = self._namespaces.setdefault(ns, _StubNamespaceData())
            if document_id in store.documents and store.documents[document_id] == text:
                return IngestResult(
                    document_id=document_id,
                    namespace=ns,
                    status="skipped",
                    detail="idempotent duplicate content",
                )
            # Clean old entity references if re-ingesting same doc_id
            for doc_set in store.entities.values():
                doc_set.discard(document_id)
            store.documents[document_id] = text
            for ent in self._extract_entities(text):
                store.entities.setdefault(ent, set()).add(document_id)
        return IngestResult(document_id=document_id, namespace=ns, status="indexed")

    async def query(
        self,
        scope: TenantScope,
        question: str,
        *,
        mode: RetrievalMode = "hybrid",
    ) -> QueryResult:
        ns = scope.namespace
        tokens = [t.lower() for t in question.split() if len(t) > 2]
        async with self._lock:
            store = self._namespaces.get(ns)
            if not store or not store.documents:
                return QueryResult(
                    namespace=ns,
                    mode=mode,
                    answer="Insufficient evidence in authorized workspace.",
                    insufficient_evidence=True,
                )
            citations: list[Citation] = []
            for doc_id, body in store.documents.items():
                lower = body.lower()
                if any(tok in lower for tok in tokens):
                    citations.append(
                        Citation(
                            document_id=doc_id,
                            snippet=body[:240],
                            score=1.0,
                        )
                    )
        if not citations:
            return QueryResult(
                namespace=ns,
                mode=mode,
                answer="Insufficient evidence in authorized workspace.",
                insufficient_evidence=True,
            )
        combined = " | ".join(c.snippet for c in citations)
        return QueryResult(
            namespace=ns,
            mode=mode,
            answer=combined,
            citations=citations,
            evidence_count=len(citations),
        )

    async def delete_document(self, scope: TenantScope, document_id: str) -> DeleteResult:
        ns = scope.namespace
        async with self._lock:
            store = self._namespaces.get(ns)
            if not store or document_id not in store.documents:
                return DeleteResult(
                    document_id=document_id,
                    namespace=ns,
                    deleted=False,
                    verified_clean=True,
                    detail="document not found in namespace",
                )
            del store.documents[document_id]
            empty_entities: list[str] = []
            for ent, doc_ids in store.entities.items():
                doc_ids.discard(document_id)
                if not doc_ids:
                    empty_entities.append(ent)
            for ent in empty_entities:
                del store.entities[ent]
            still_present = document_id in store.documents
        return DeleteResult(
            document_id=document_id,
            namespace=ns,
            deleted=True,
            verified_clean=not still_present,
            detail="removed document and pruned orphan entities",
        )

    async def inspect_store_keys(self, scope: TenantScope) -> StoreInspection:
        ns = scope.namespace
        async with self._lock:
            store = self._namespaces.get(ns)
            if not store:
                return StoreInspection(namespace=ns)
            return StoreInspection(
                namespace=ns,
                document_ids=sorted(store.documents.keys()),
                raw_keys=sorted(f"{ns}:doc:{d}" for d in store.documents)
                + sorted(f"{ns}:ent:{e}" for e in store.entities),
                snippet_samples=[v[:240] for v in store.documents.values()],
            )

    async def aclose(self) -> None:
        return None


class LightRAGHTTPStore:
    """HTTP adapter talking to the dedicated LightRAG Docker container."""

    def __init__(self, *, base_url: str, api_key: str = "", timeout: float = 30.0) -> None:
        if not base_url:
            raise ProviderNotConfiguredError("LIGHTRAG_BASE_URL is required for rag_mode=http.")
        headers: dict[str, str] = {"Content-Type": "application/json"}
        if api_key:
            headers["X-API-Key"] = api_key
        self._base_url = base_url.rstrip("/")
        self._client = httpx.AsyncClient(
            base_url=self._base_url,
            headers=headers,
            timeout=timeout,
        )

    @staticmethod
    def _mode_map(mode: RetrievalMode) -> str:
        return {"vector": "naive", "graph": "global", "hybrid": "hybrid"}[mode]

    async def capabilities(self) -> CapabilityReport:
        try:
            resp = await self._client.get("/health")
            resp.raise_for_status()
            payload = resp.json()
        except httpx.TimeoutException as exc:
            raise AdapterTimeoutError("LightRAG /health timed out.") from exc
        return CapabilityReport(
            adapter="LightRAGHTTPStore",
            mode="http",
            version=str(payload.get("version", "unknown")),
            supported_modes=["vector", "graph", "hybrid"],
            supports_namespace_isolation=bool(payload.get("workspace")),
            supports_granular_delete=True,
            extra=payload,
        )

    async def ingest_text(
        self,
        scope: TenantScope,
        document_id: str,
        text: str,
        metadata: dict[str, Any] | None = None,
    ) -> IngestResult:
        try:
            resp = await self._client.post(
                "/documents/text",
                json={"text": text, "file_source": document_id},
                headers={"X-LightRAG-Workspace": scope.namespace},
            )
            resp.raise_for_status()
        except httpx.TimeoutException as exc:
            raise AdapterTimeoutError("LightRAG ingest timed out.") from exc
        return IngestResult(
            document_id=document_id,
            namespace=scope.namespace,
            status="indexed",
            detail=f"http:{resp.status_code}",
        )

    async def query(
        self,
        scope: TenantScope,
        question: str,
        *,
        mode: RetrievalMode = "hybrid",
    ) -> QueryResult:
        try:
            resp = await self._client.post(
                "/query",
                json={"query": question, "mode": self._mode_map(mode)},
                headers={"X-LightRAG-Workspace": scope.namespace},
            )
            resp.raise_for_status()
        except httpx.TimeoutException as exc:
            raise AdapterTimeoutError("LightRAG query timed out.") from exc
        body = resp.json()
        answer = str(body.get("response", ""))
        return QueryResult(
            namespace=scope.namespace,
            mode=mode,
            answer=answer,
            evidence_count=1 if answer else 0,
            insufficient_evidence=not bool(answer.strip()),
        )

    async def delete_document(self, scope: TenantScope, document_id: str) -> DeleteResult:
        try:
            resp = await self._client.request(
                "DELETE",
                "/documents/delete_document",
                json={"doc_ids": [document_id]},
                headers={"X-LightRAG-Workspace": scope.namespace},
            )
            resp.raise_for_status()
        except httpx.TimeoutException as exc:
            raise AdapterTimeoutError("LightRAG delete timed out.") from exc
        return DeleteResult(
            document_id=document_id,
            namespace=scope.namespace,
            deleted=True,
            verified_clean=False,
            detail="Verify via post-delete query probe (ADR-007).",
        )

    async def inspect_store_keys(self, scope: TenantScope) -> StoreInspection:
        return StoreInspection(
            namespace=scope.namespace,
            raw_keys=[],
            snippet_samples=["Direct store inspection runs against Postgres/Neo4j in Phase 0."],
        )

    async def aclose(self) -> None:
        await self._client.aclose()
