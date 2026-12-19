"""Tenant & tenant-scoped workspace routes (PRD §12)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, status

from knowledgeos.api.deps import get_current_context, get_tenant_service
from knowledgeos.api.schemas import CreateTenantRequest, CreateWorkspaceRequest
from knowledgeos.domain.models import AuthContext, Tenant, Workspace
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
) -> list[Tenant]:
    return await svc.list_tenants(ctx)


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
) -> list[Workspace]:
    return await svc.list_workspaces(ctx, tenant_id)
