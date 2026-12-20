"""Phase 4 Governance routes: document versions, workspace config, archive, usage & cost."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from knowledgeos.api.deps import get_current_context, get_governance_service
from knowledgeos.api.schemas import UpdateWorkspaceConfigRequest
from knowledgeos.domain.models import (
    AuthContext,
    DocumentVersion,
    UsageSummary,
    Workspace,
    WorkspaceKnowledgeConfig,
)
from knowledgeos.services.governance_service import GovernanceService

router = APIRouter(tags=["governance"])


@router.get("/documents/{document_id}/versions", response_model=list[DocumentVersion])
async def list_document_versions(
    document_id: str,
    ctx: Annotated[AuthContext, Depends(get_current_context)],
    svc: Annotated[GovernanceService, Depends(get_governance_service)],
) -> list[DocumentVersion]:
    return await svc.list_document_versions(ctx, document_id)


@router.get("/workspaces/{workspace_id}/config", response_model=WorkspaceKnowledgeConfig)
async def get_workspace_config(
    workspace_id: str,
    ctx: Annotated[AuthContext, Depends(get_current_context)],
    svc: Annotated[GovernanceService, Depends(get_governance_service)],
) -> WorkspaceKnowledgeConfig:
    return await svc.get_workspace_config(ctx, workspace_id)


@router.put("/workspaces/{workspace_id}/config", response_model=WorkspaceKnowledgeConfig)
async def update_workspace_config(
    workspace_id: str,
    payload: UpdateWorkspaceConfigRequest,
    ctx: Annotated[AuthContext, Depends(get_current_context)],
    svc: Annotated[GovernanceService, Depends(get_governance_service)],
) -> WorkspaceKnowledgeConfig:
    return await svc.update_workspace_config(
        ctx,
        workspace_id,
        default_retrieval_mode=payload.default_retrieval_mode,
        llm_model_alias=payload.llm_model_alias,
        embedding_model_alias=payload.embedding_model_alias,
        ocr_enabled=payload.ocr_enabled,
        retention_days=payload.retention_days,
    )


@router.post("/workspaces/{workspace_id}/archive", response_model=Workspace)
async def archive_workspace(
    workspace_id: str,
    ctx: Annotated[AuthContext, Depends(get_current_context)],
    svc: Annotated[GovernanceService, Depends(get_governance_service)],
) -> Workspace:
    return await svc.archive_workspace(ctx, workspace_id)


@router.get("/tenants/{tenant_id}/usage", response_model=UsageSummary)
async def get_usage_summary(
    tenant_id: str,
    ctx: Annotated[AuthContext, Depends(get_current_context)],
    svc: Annotated[GovernanceService, Depends(get_governance_service)],
) -> UsageSummary:
    return await svc.get_usage_summary(ctx, tenant_id)
