"""Workspace detail, update, and scoped member RBAC routes (PRD §12)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from knowledgeos.api.deps import get_current_context, get_workspace_service
from knowledgeos.api.schemas import AddMemberRequest, UpdateWorkspaceRequest
from knowledgeos.domain.models import AuthContext, Workspace, WorkspaceMembership
from knowledgeos.services.workspace_service import WorkspaceService

router = APIRouter(prefix="/workspaces", tags=["workspaces"])


@router.get("/{workspace_id}", response_model=Workspace)
async def get_workspace(
    workspace_id: str,
    ctx: Annotated[AuthContext, Depends(get_current_context)],
    svc: Annotated[WorkspaceService, Depends(get_workspace_service)],
) -> Workspace:
    return await svc.get_workspace(ctx, workspace_id)


@router.patch("/{workspace_id}", response_model=Workspace)
async def update_workspace(
    workspace_id: str,
    payload: UpdateWorkspaceRequest,
    ctx: Annotated[AuthContext, Depends(get_current_context)],
    svc: Annotated[WorkspaceService, Depends(get_workspace_service)],
) -> Workspace:
    return await svc.update_workspace(
        ctx,
        workspace_id,
        name=payload.name,
        description=payload.description,
        category=payload.category,
        status=payload.status,
    )


@router.get("/{workspace_id}/members", response_model=list[WorkspaceMembership])
async def list_members(
    workspace_id: str,
    ctx: Annotated[AuthContext, Depends(get_current_context)],
    svc: Annotated[WorkspaceService, Depends(get_workspace_service)],
) -> list[WorkspaceMembership]:
    return await svc.list_members(ctx, workspace_id)


@router.post(
    "/{workspace_id}/members",
    response_model=WorkspaceMembership,
    status_code=status.HTTP_201_CREATED,
)
async def add_member(
    workspace_id: str,
    payload: AddMemberRequest,
    ctx: Annotated[AuthContext, Depends(get_current_context)],
    svc: Annotated[WorkspaceService, Depends(get_workspace_service)],
) -> WorkspaceMembership:
    return await svc.add_member(ctx, workspace_id, user_email=payload.email, role=payload.role)


@router.delete("/{workspace_id}/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_member(
    workspace_id: str,
    user_id: str,
    ctx: Annotated[AuthContext, Depends(get_current_context)],
    svc: Annotated[WorkspaceService, Depends(get_workspace_service)],
) -> Response:
    await svc.remove_member(ctx, workspace_id, user_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
