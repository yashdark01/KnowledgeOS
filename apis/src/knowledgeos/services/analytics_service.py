"""Workspace analytics service (document counts, queries, feedback)."""

from __future__ import annotations

from knowledgeos.domain.errors import AuthorizationError, NotFoundError
from knowledgeos.domain.models import AuthContext, WorkspaceAnalytics
from knowledgeos.ports.repository import MetadataRepository


class AnalyticsService:
    def __init__(self, repo: MetadataRepository) -> None:
        self._repo = repo

    async def get_workspace_analytics(
        self, ctx: AuthContext, workspace_id: str
    ) -> WorkspaceAnalytics:
        ws = await self._repo.get_workspace(workspace_id)
        if ws is None:
            raise NotFoundError("Workspace not found.")
        tm = await self._repo.get_tenant_membership(ws.tenant_id, ctx.user_id)
        wm = await self._repo.get_workspace_membership(workspace_id, ctx.user_id)
        is_tenant_admin = tm is not None and tm.role in {"platform_admin", "tenant_admin"}
        if not is_tenant_admin and wm is None:
            raise AuthorizationError("You do not have permission to view workspace analytics.")
        return await self._repo.get_workspace_analytics(ws.tenant_id, ws.workspace_id)
