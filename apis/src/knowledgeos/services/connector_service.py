"""External storage connector lifecycle & sync service (DOC-10)."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from knowledgeos.adapters.connectors.https_url import HTTPSUrlConnector
from knowledgeos.adapters.connectors.s3_prefix import S3PrefixConnector
from knowledgeos.domain.errors import KnowledgeOSError, NotFoundError
from knowledgeos.domain.models import (
    AuthContext,
    ConnectorSyncResult,
    ConnectorType,
    ExternalConnector,
)
from knowledgeos.ports.connector import StorageConnector
from knowledgeos.ports.ocr import OCRProvider
from knowledgeos.ports.repository import MetadataRepository
from knowledgeos.services.audit_service import AuditService
from knowledgeos.services.document_service import DocumentService

_REDACTED_KEYS = {"access_key", "secret_key", "token", "api_key", "password"}


def redact_config(config: dict[str, Any]) -> dict[str, Any]:
    return {k: ("***" if k.lower() in _REDACTED_KEYS else v) for k, v in config.items()}


class ConnectorService:
    def __init__(
        self,
        repo: MetadataRepository,
        doc_svc: DocumentService,
        ocr: OCRProvider,
        audit: AuditService,
        connectors: dict[str, StorageConnector] | None = None,
    ) -> None:
        self._repo = repo
        self._doc_svc = doc_svc
        self._ocr = ocr
        self._audit = audit
        self._connectors: dict[str, StorageConnector] = connectors or {
            "s3_prefix": S3PrefixConnector(),
            "https_url": HTTPSUrlConnector(),
        }

    async def create_connector(
        self,
        ctx: AuthContext,
        workspace_id: str,
        *,
        name: str,
        connector_type: ConnectorType,
        config: dict[str, Any],
    ) -> ExternalConnector:
        ws = await self._doc_svc.ensure_workspace_access(
            ctx, workspace_id, min_role="workspace_admin"
        )
        if connector_type not in self._connectors:
            raise KnowledgeOSError(f"Unsupported connector type '{connector_type}'.")
        now = datetime.now(UTC)
        conn = ExternalConnector(
            connector_id=f"conn_{uuid4().hex[:16]}",
            tenant_id=ws.tenant_id,
            workspace_id=ws.workspace_id,
            name=name.strip(),
            connector_type=connector_type,
            config=dict(config),
            created_by=ctx.user_id,
            created_at=now,
            updated_at=now,
        )
        saved = await self._repo.create_connector(conn)
        await self._audit.record(
            tenant_id=ws.tenant_id,
            workspace_id=ws.workspace_id,
            actor_user_id=ctx.user_id,
            action="connector.created",
            resource_type="connector",
            resource_id=saved.connector_id,
            trace_id=ctx.trace_id,
            metadata={"connector_type": connector_type, "name": saved.name},
        )
        return saved.model_copy(update={"config": redact_config(saved.config)})

    async def list_connectors(self, ctx: AuthContext, workspace_id: str) -> list[ExternalConnector]:
        await self._doc_svc.ensure_workspace_access(ctx, workspace_id, min_role="reader")
        rows = await self._repo.list_connectors(workspace_id)
        return [r.model_copy(update={"config": redact_config(r.config)}) for r in rows]

    async def delete_connector(self, ctx: AuthContext, connector_id: str) -> dict[str, object]:
        conn = await self._repo.get_connector(connector_id)
        if conn is None:
            raise NotFoundError("Connector not found.")
        await self._doc_svc.ensure_workspace_access(
            ctx, conn.workspace_id, min_role="workspace_admin"
        )
        await self._repo.delete_connector(connector_id)
        await self._audit.record(
            tenant_id=conn.tenant_id,
            workspace_id=conn.workspace_id,
            actor_user_id=ctx.user_id,
            action="connector.deleted",
            resource_type="connector",
            resource_id=connector_id,
            trace_id=ctx.trace_id,
        )
        return {"connector_id": connector_id, "deleted": True}

    async def sync_connector(self, ctx: AuthContext, connector_id: str) -> ConnectorSyncResult:
        conn = await self._repo.get_connector(connector_id)
        if conn is None:
            raise NotFoundError("Connector not found.")
        await self._doc_svc.ensure_workspace_access(ctx, conn.workspace_id, min_role="contributor")
        adapter = self._connectors.get(conn.connector_type)
        if adapter is None:
            raise KnowledgeOSError(f"Connector adapter '{conn.connector_type}' is not registered.")

        items = await adapter.list_and_fetch(conn.config)
        ingested = 0
        errors: list[str] = []
        for item in items:
            try:
                extracted = await self._ocr.extract(
                    item.content, mime_type=item.mime_type, filename=item.filename
                )
                await self._doc_svc.register_document(
                    ctx,
                    conn.workspace_id,
                    filename=item.filename,
                    mime_type=item.mime_type,
                    content=extracted.text,
                )
                ingested += 1
            except Exception as exc:
                errors.append(f"{item.filename}: {str(exc)[:180]}")

        now = datetime.now(UTC)
        updated = conn.model_copy(
            update={
                "status": "error" if errors and ingested == 0 else "active",
                "last_synced_at": now,
                "last_error": "; ".join(errors)[:300],
                "updated_at": now,
            }
        )
        await self._repo.update_connector(updated)
        await self._audit.record(
            tenant_id=conn.tenant_id,
            workspace_id=conn.workspace_id,
            actor_user_id=ctx.user_id,
            action="connector.synced",
            resource_type="connector",
            resource_id=connector_id,
            trace_id=ctx.trace_id,
            metadata={"fetched": len(items), "ingested": ingested, "failed": len(errors)},
        )
        return ConnectorSyncResult(
            connector_id=connector_id,
            fetched=len(items),
            ingested=ingested,
            failed=len(errors),
            errors=errors,
        )
