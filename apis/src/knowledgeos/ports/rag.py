"""RAG store port encapsulating LightRAG (server container or embedded library)."""

from __future__ import annotations

from typing import Any, Protocol

from knowledgeos.domain.models import (
    CapabilityReport,
    DeleteResult,
    IngestResult,
    QueryResult,
    RetrievalMode,
    StoreInspection,
    TenantScope,
)


class RAGStore(Protocol):
    async def capabilities(self) -> CapabilityReport: ...

    async def ingest_text(
        self,
        scope: TenantScope,
        document_id: str,
        text: str,
        metadata: dict[str, Any] | None = None,
    ) -> IngestResult: ...

    async def query(
        self,
        scope: TenantScope,
        question: str,
        *,
        mode: RetrievalMode = "hybrid",
    ) -> QueryResult: ...

    async def delete_document(self, scope: TenantScope, document_id: str) -> DeleteResult: ...

    async def inspect_store_keys(self, scope: TenantScope) -> StoreInspection: ...

    async def aclose(self) -> None: ...
