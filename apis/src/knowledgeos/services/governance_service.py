"""Phase 4 Governance service: document versions, workspace config, archive, and usage/cost."""

from __future__ import annotations

from datetime import UTC, datetime

from knowledgeos.domain.errors import AuthorizationError, NotFoundError
from knowledgeos.domain.models import (
    AuthContext,
    DocumentVersion,
    RetrievalMode,
    UsageSummary,
    Workspace,
    WorkspaceKnowledgeConfig,
)
from knowledgeos.ports.repository import MetadataRepository
from knowledgeos.services.audit_service import AuditService


class GovernanceService:
    def __init__(self, repo: MetadataRepository, audit: AuditService) -> None:
        self._repo = repo
        self._audit = audit

    async def _require_ws(
        self, ctx: AuthContext, workspace_id: str, *, require_admin: bool = False
    ) -> Workspace:
        ws = await self._repo.get_workspace(workspace_id)
        if ws is None:
            raise NotFoundError("Workspace not found.")
        tm = await self._repo.get_tenant_membership(ws.tenant_id, ctx.user_id)
        is_tenant_admin = tm is not None and tm.role in {"platform_admin", "tenant_admin"}
        wm = await self._repo.get_workspace_membership(workspace_id, ctx.user_id)
        if require_admin:
            if not is_tenant_admin and (wm is None or wm.role != "workspace_admin"):
                raise AuthorizationError("Workspace admin permission required.")
            return ws
        if not is_tenant_admin and wm is None:
            raise AuthorizationError("You do not have permission to access this workspace.")
        return ws

    async def list_document_versions(
        self, ctx: AuthContext, document_id: str
    ) -> list[DocumentVersion]:
        doc = await self._repo.get_document_record(document_id)
        if doc is None:
            raise NotFoundError("Document not found.")
        await self._require_ws(ctx, doc.workspace_id, require_admin=False)
        return await self._repo.list_document_versions(document_id)

    async def get_workspace_config(
        self, ctx: AuthContext, workspace_id: str
    ) -> WorkspaceKnowledgeConfig:
        ws = await self._require_ws(ctx, workspace_id, require_admin=False)
        cfg = await self._repo.get_workspace_config(workspace_id)
        return cfg or WorkspaceKnowledgeConfig(workspace_id=ws.workspace_id, tenant_id=ws.tenant_id)

    async def update_workspace_config(
        self,
        ctx: AuthContext,
        workspace_id: str,
        *,
        default_retrieval_mode: RetrievalMode,
        llm_model_alias: str,
        embedding_model_alias: str,
        ocr_enabled: bool,
        retention_days: int,
    ) -> WorkspaceKnowledgeConfig:
        ws = await self._require_ws(ctx, workspace_id, require_admin=True)
        cfg = WorkspaceKnowledgeConfig(
            workspace_id=ws.workspace_id,
            tenant_id=ws.tenant_id,
            default_retrieval_mode=default_retrieval_mode,
            llm_model_alias=llm_model_alias.strip(),
            embedding_model_alias=embedding_model_alias.strip(),
            ocr_enabled=ocr_enabled,
            retention_days=retention_days,
            updated_at=datetime.now(UTC),
        )
        saved = await self._repo.upsert_workspace_config(cfg)
        await self._audit.record(
            tenant_id=ws.tenant_id,
            workspace_id=ws.workspace_id,
            actor_user_id=ctx.user_id,
            action="workspace.config_updated",
            resource_type="workspace_config",
            resource_id=ws.workspace_id,
            trace_id=ctx.trace_id,
            metadata={"mode": default_retrieval_mode, "retention_days": retention_days},
        )
        return saved

    async def archive_workspace(self, ctx: AuthContext, workspace_id: str) -> Workspace:
        ws = await self._repo.get_workspace(workspace_id)
        if ws is None:
            raise NotFoundError("Workspace not found.")
        tm = await self._repo.get_tenant_membership(ws.tenant_id, ctx.user_id)
        if tm is None or tm.role not in {"platform_admin", "tenant_admin"}:
            raise AuthorizationError("Only tenant administrators can archive workspaces.")
        archived = ws.model_copy(update={"status": "archived"})
        saved = await self._repo.update_workspace(archived)
        await self._audit.record(
            tenant_id=ws.tenant_id,
            workspace_id=ws.workspace_id,
            actor_user_id=ctx.user_id,
            action="workspace.archived",
            resource_type="workspace",
            resource_id=ws.workspace_id,
            trace_id=ctx.trace_id,
        )
        return saved

    async def get_usage_summary(self, ctx: AuthContext, tenant_id: str) -> UsageSummary:
        tm = await self._repo.get_tenant_membership(tenant_id, ctx.user_id)
        if tm is None or tm.role not in {"platform_admin", "tenant_admin", "auditor"}:
            raise AuthorizationError("You do not have permission to view usage metrics.")
        return await self._repo.get_usage_summary(tenant_id)
