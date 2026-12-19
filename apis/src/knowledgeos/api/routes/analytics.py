"""Workspace analytics route (PRD §12)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from knowledgeos.api.deps import get_analytics_service, get_current_context
from knowledgeos.domain.models import AuthContext, WorkspaceAnalytics
from knowledgeos.services.analytics_service import AnalyticsService

router = APIRouter(tags=["analytics"])


@router.get("/workspaces/{workspace_id}/analytics", response_model=WorkspaceAnalytics)
async def get_workspace_analytics(
    workspace_id: str,
    ctx: Annotated[AuthContext, Depends(get_current_context)],
    svc: Annotated[AnalyticsService, Depends(get_analytics_service)],
) -> WorkspaceAnalytics:
    return await svc.get_workspace_analytics(ctx, workspace_id)
