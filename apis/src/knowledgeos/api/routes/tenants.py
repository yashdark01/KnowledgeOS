"""Tenant & tenant-scoped workspace routes (PRD §12)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from knowledgeos.api.deps import get_current_context, get_query_service, get_tenant_service
from knowledgeos.api.schemas import (
    CreateTenantRequest,
    CreateWorkspaceRequest,
    CrossWorkspaceSearchRequest,
)
from knowledgeos.domain.models import AuthContext, CrossWorkspaceCitation, Tenant, Workspace
from knowledgeos.services.query_service import QueryService
from knowledgeos.services.tenant_service import TenantService

router = APIRouter(prefix="/tenants", tags=["tenants"])


@router.post("", response_model=Tenant, status_code=status.HTTP_201_CREATED)
async def create_tenant(
    payload: CreateTenantRequest,
    ctx: Annotated[AuthContext, Depends(get_current_context)],
    svc: Annotated[TenantService, Depends(get_tenant_service)],
) -> Tenant:
    return await svc.create_tenant(ctx, name=payload.name, slug=payload.slug)


@router.get("", response_model=list[Tenant])
async def list_tenants(
    ctx: Annotated[AuthContext, Depends(get_current_context)],
    svc: Annotated[TenantService, Depends(get_tenant_service)],
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> list[Tenant]:
    return await svc.list_tenants(ctx, limit=limit, offset=offset)


@router.get("/{tenant_id}", response_model=Tenant)
async def get_tenant(
    tenant_id: str,
    ctx: Annotated[AuthContext, Depends(get_current_context)],
    svc: Annotated[TenantService, Depends(get_tenant_service)],
) -> Tenant:
    return await svc.get_tenant(ctx, tenant_id)


@router.post(
    "/{tenant_id}/workspaces", response_model=Workspace, status_code=status.HTTP_201_CREATED
)
async def create_workspace(
    tenant_id: str,
    payload: CreateWorkspaceRequest,
    ctx: Annotated[AuthContext, Depends(get_current_context)],
    svc: Annotated[TenantService, Depends(get_tenant_service)],
) -> Workspace:
    return await svc.create_workspace(
        ctx,
        tenant_id,
        name=payload.name,
        slug=payload.slug,
        description=payload.description,
        category=payload.category,
    )


@router.get("/{tenant_id}/workspaces", response_model=list[Workspace])
async def list_workspaces(
    tenant_id: str,
    ctx: Annotated[AuthContext, Depends(get_current_context)],
    svc: Annotated[TenantService, Depends(get_tenant_service)],
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> list[Workspace]:
    return await svc.list_workspaces(ctx, tenant_id, limit=limit, offset=offset)


@router.post("/{tenant_id}/search", response_model=list[CrossWorkspaceCitation])
async def search_cross_workspace(
    tenant_id: str,
    payload: CrossWorkspaceSearchRequest,
    ctx: Annotated[AuthContext, Depends(get_current_context)],
    query_svc: Annotated[QueryService, Depends(get_query_service)],
) -> list[CrossWorkspaceCitation]:
    return await query_svc.search_cross_workspace(
        ctx,
        tenant_id,
        query=payload.query,
        workspace_ids=payload.workspace_ids,
        mode=payload.mode,
        limit=payload.limit,
    )
