"""Document lifecycle service (upload session, register, ingest, retry, reprocess, delete)."""

from __future__ import annotations

import hashlib
import re
from datetime import UTC, datetime
from uuid import uuid4

from knowledgeos.domain.errors import (
    AuthorizationError,
    KnowledgeOSError,
    NotFoundError,
)
from knowledgeos.domain.events import MessageEnvelope
from knowledgeos.domain.models import (
    AuthContext,
    DocumentRecord,
    DocumentVersion,
    TenantScope,
    UploadSession,
    Workspace,
)
from knowledgeos.ports.queue import MessageQueue
from knowledgeos.ports.rag import RAGStore
from knowledgeos.ports.repository import MetadataRepository
from knowledgeos.ports.storage import ObjectStorage
from knowledgeos.services.audit_service import AuditService

_SAFE_NAME_RE = re.compile(r"[^a-zA-Z0-9._-]+")
_MAX_FILE_BYTES = 25 * 1024 * 1024  # 25 MB MVP limit


def _safe_filename(name: str) -> str:
    cleaned = _SAFE_NAME_RE.sub("_", name.strip()).strip("._")
    return cleaned or "document.txt"


class DocumentService:
    def __init__(
        self,
        repo: MetadataRepository,
        storage: ObjectStorage,
        queue: MessageQueue,
        rag: RAGStore,
        audit: AuditService,
    ) -> None:
        self._repo = repo
        self._storage = storage
        self._queue = queue
        self._rag = rag
        self._audit = audit

    async def ensure_workspace_access(
        self, ctx: AuthContext, workspace_id: str, *, min_role: str = "reader"
    ) -> Workspace:
        return await self._require_ws(ctx, workspace_id, min_role=min_role)

    async def _require_ws(
        self, ctx: AuthContext, workspace_id: str, *, min_role: str = "reader"
    ) -> Workspace:
        ws = await self._repo.get_workspace(workspace_id)
        if ws is None:
            raise NotFoundError("Workspace not found.")
        tm = await self._repo.get_tenant_membership(ws.tenant_id, ctx.user_id)
        is_tenant_admin = tm is not None and tm.role in {"platform_admin", "tenant_admin"}
        if is_tenant_admin:
            return ws
        wm = await self._repo.get_workspace_membership(workspace_id, ctx.user_id)
        if wm is None:
            raise AuthorizationError("You do not have permission to access this workspace.")
        rank = {"reader": 1, "auditor": 1, "contributor": 2, "workspace_admin": 3}
        if rank.get(wm.role, 0) < rank.get(min_role, 1):
            raise AuthorizationError("Insufficient workspace role for this operation.")
        return ws

    async def create_upload_session(
        self,
        ctx: AuthContext,
        workspace_id: str,
        *,
        filename: str,
        mime_type: str,
        size_bytes: int,
    ) -> UploadSession:
        if size_bytes <= 0 or size_bytes > _MAX_FILE_BYTES:
            raise KnowledgeOSError(f"File size must be between 1 and {_MAX_FILE_BYTES} bytes.")
        ws = await self._require_ws(ctx, workspace_id, min_role="contributor")
        doc_id = f"doc_{uuid4().hex[:16]}"
        safe_name = _safe_filename(filename)
        object_key = f"{ws.tenant_id}/{ws.workspace_id}/{doc_id}/{safe_name}"
        upload_url = await self._storage.presign_put(
            object_key, content_type=mime_type, expires_in=900
        )
        return UploadSession(
            upload_id=f"upl_{uuid4().hex[:16]}",
            tenant_id=ws.tenant_id,
            workspace_id=ws.workspace_id,
            document_id=doc_id,
            filename=safe_name,
            mime_type=mime_type,
            size_bytes=size_bytes,
            object_key=object_key,
            upload_url=upload_url,
        )

    async def register_document(
        self,
        ctx: AuthContext,
        workspace_id: str,
        *,
        filename: str,
        mime_type: str = "text/plain",
        content: str = "",
        document_id: str | None = None,
        checksum_sha256: str | None = None,
    ) -> DocumentRecord:
        ws = await self._require_ws(ctx, workspace_id, min_role="contributor")
        if ws.status == "archived":
            raise KnowledgeOSError("Workspace is archived; new uploads are disabled.")
        doc_id = document_id or f"doc_{uuid4().hex[:16]}"
        safe_name = _safe_filename(filename)
        raw_bytes = content.encode("utf-8")
        digest = checksum_sha256 or hashlib.sha256(raw_bytes).hexdigest()
        object_key = f"{ws.tenant_id}/{ws.workspace_id}/{doc_id}/{safe_name}"

        if raw_bytes:
            await self._storage.put(object_key, raw_bytes, content_type=mime_type)

        record = DocumentRecord(
            document_id=doc_id,
            tenant_id=ws.tenant_id,
            workspace_id=ws.workspace_id,
            filename=safe_name,
            mime_type=mime_type,
            size_bytes=len(raw_bytes),
            checksum_sha256=digest,
            object_key=object_key,
            status="queued",
        )
        await self._repo.create_document_record(record)
        await self._repo.add_document_version(
            DocumentVersion(
                version_id=f"ver_{uuid4().hex[:16]}",
                document_id=doc_id,
                tenant_id=ws.tenant_id,
                workspace_id=ws.workspace_id,
                version_number=record.version,
                object_key=object_key,
                checksum_sha256=digest,
                size_bytes=len(raw_bytes),
                status=record.status,
            )
        )
        await self._queue.publish(
            MessageEnvelope(
                job_type="document.ingest",
                tenant_id=ws.tenant_id,
                workspace_id=ws.workspace_id,
                document_id=doc_id,
                object_key=object_key,
                idempotency_key=f"{ws.tenant_id}:{ws.workspace_id}:{doc_id}:{digest}",
                trace_id=ctx.trace_id,
            )
        )

        if content.strip():
            scope = TenantScope(
                tenant_id=ws.tenant_id, workspace_id=ws.workspace_id, trace_id=ctx.trace_id
            )
            try:
                await self._rag.ingest_text(
                    scope, doc_id, content, metadata={"filename": safe_name}
                )
                record = record.model_copy(
                    update={"status": "indexed", "updated_at": datetime.now(UTC)}
                )
            except Exception as exc:
                record = record.model_copy(
                    update={
                        "status": "failed",
                        "error_message": str(exc)[:300],
                        "updated_at": datetime.now(UTC),
                    }
                )
            await self._repo.update_document_record(record)

        await self._audit.record(
            tenant_id=ws.tenant_id,
            workspace_id=ws.workspace_id,
            actor_user_id=ctx.user_id,
            action="document.uploaded",
            resource_type="document",
            resource_id=doc_id,
            trace_id=ctx.trace_id,
            metadata={"filename": safe_name, "status": record.status},
        )
        return record

    async def list_documents(
        self, ctx: AuthContext, workspace_id: str, *, limit: int = 50, offset: int = 0
    ) -> list[DocumentRecord]:
        await self._require_ws(ctx, workspace_id, min_role="reader")
        return await self._repo.list_document_records(workspace_id, limit=limit, offset=offset)

    async def get_document(self, ctx: AuthContext, document_id: str) -> DocumentRecord:
        doc = await self._repo.get_document_record(document_id)
        if doc is None or doc.status == "deleted":
            raise NotFoundError("Document not found.")
        await self._require_ws(ctx, doc.workspace_id, min_role="reader")
        return doc

    async def retry_document(self, ctx: AuthContext, document_id: str) -> DocumentRecord:
        doc = await self.get_document(ctx, document_id)
        await self._require_ws(ctx, doc.workspace_id, min_role="contributor")
        if doc.status not in {"failed", "retry_wait"}:
            raise KnowledgeOSError(f"Document in status '{doc.status}' is not eligible for retry.")
        updated = doc.model_copy(
            update={"status": "queued", "error_message": "", "updated_at": datetime.now(UTC)}
        )
        await self._repo.update_document_record(updated)
        await self._queue.publish(
            MessageEnvelope(
                job_type="document.retry",
                tenant_id=doc.tenant_id,
                workspace_id=doc.workspace_id,
                document_id=doc.document_id,
                object_key=doc.object_key,
                idempotency_key=f"{doc.document_id}:retry:{doc.version}",
                trace_id=ctx.trace_id,
            )
        )
        await self._audit.record(
            tenant_id=doc.tenant_id,
            workspace_id=doc.workspace_id,
            actor_user_id=ctx.user_id,
            action="document.retried",
            resource_type="document",
            resource_id=doc.document_id,
            trace_id=ctx.trace_id,
        )
        return updated

    async def reprocess_document(self, ctx: AuthContext, document_id: str) -> DocumentRecord:
        doc = await self.get_document(ctx, document_id)
        await self._require_ws(ctx, doc.workspace_id, min_role="contributor")
        updated = doc.model_copy(
            update={
                "status": "queued",
                "error_message": "",
                "version": doc.version + 1,
                "updated_at": datetime.now(UTC),
            }
        )
        await self._repo.update_document_record(updated)
        await self._repo.add_document_version(
            DocumentVersion(
                version_id=f"ver_{uuid4().hex[:16]}",
                document_id=doc.document_id,
                tenant_id=doc.tenant_id,
                workspace_id=doc.workspace_id,
                version_number=updated.version,
                object_key=doc.object_key,
                checksum_sha256=doc.checksum_sha256,
                size_bytes=doc.size_bytes,
                status=updated.status,
            )
        )
        await self._queue.publish(
            MessageEnvelope(
                job_type="document.reprocess",
                tenant_id=doc.tenant_id,
                workspace_id=doc.workspace_id,
                document_id=doc.document_id,
                object_key=doc.object_key,
                idempotency_key=f"{doc.document_id}:v{updated.version}",
                trace_id=ctx.trace_id,
            )
        )
        await self._audit.record(
            tenant_id=doc.tenant_id,
            workspace_id=doc.workspace_id,
            actor_user_id=ctx.user_id,
            action="document.reprocessed",
            resource_type="document",
            resource_id=doc.document_id,
            trace_id=ctx.trace_id,
            metadata={"version": updated.version},
        )
        return updated

    async def delete_document(self, ctx: AuthContext, document_id: str) -> DocumentRecord:
        doc = await self.get_document(ctx, document_id)
        await self._require_ws(ctx, doc.workspace_id, min_role="workspace_admin")
        scope = TenantScope(
            tenant_id=doc.tenant_id, workspace_id=doc.workspace_id, trace_id=ctx.trace_id
        )
        await self._rag.delete_document(scope, doc.document_id)
        await self._storage.delete(doc.object_key)
        deleted = doc.model_copy(update={"status": "deleted", "updated_at": datetime.now(UTC)})
        await self._repo.update_document_record(deleted)
        await self._audit.record(
            tenant_id=doc.tenant_id,
            workspace_id=doc.workspace_id,
            actor_user_id=ctx.user_id,
            action="document.deleted",
            resource_type="document",
            resource_id=doc.document_id,
            trace_id=ctx.trace_id,
        )
        return deleted
