"""Workspace management & scoped member RBAC service."""

from __future__ import annotations

from knowledgeos.domain.errors import AuthorizationError, NotFoundError
from knowledgeos.domain.models import (
    AuthContext,
    TenantMembership,
    Workspace,
    WorkspaceMembership,
    WorkspaceRole,
)
from knowledgeos.ports.repository import MetadataRepository
from knowledgeos.services.audit_service import AuditService


class WorkspaceService:
    def __init__(self, repo: MetadataRepository, audit: AuditService) -> None:
        self._repo = repo
        self._audit = audit

    async def _require_workspace_access(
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
                raise AuthorizationError("You do not have permission to manage this workspace.")
            return ws

        if not is_tenant_admin and wm is None:
            raise AuthorizationError("You do not have permission to access this workspace.")
        return ws

    async def get_workspace(self, ctx: AuthContext, workspace_id: str) -> Workspace:
        return await self._require_workspace_access(ctx, workspace_id)

    async def update_workspace(
        self,
        ctx: AuthContext,
        workspace_id: str,
        *,
        name: str | None = None,
        description: str | None = None,
        category: str | None = None,
        status: str | None = None,
    ) -> Workspace:
        ws = await self._require_workspace_access(ctx, workspace_id, require_admin=True)
        updated = ws.model_copy(
            update={
                "name": name.strip() if name is not None else ws.name,
                "description": description.strip() if description is not None else ws.description,
                "category": category.strip() if category is not None else ws.category,
                "status": status.strip() if status is not None else ws.status,
            }
        )
        saved = await self._repo.update_workspace(updated)
        await self._audit.record(
            tenant_id=ws.tenant_id,
            workspace_id=ws.workspace_id,
            actor_user_id=ctx.user_id,
            action="workspace.updated",
            resource_type="workspace",
            resource_id=ws.workspace_id,
            trace_id=ctx.trace_id,
        )
        return saved

    async def list_members(self, ctx: AuthContext, workspace_id: str) -> list[WorkspaceMembership]:
        await self._require_workspace_access(ctx, workspace_id)
        members = await self._repo.list_workspace_members(workspace_id)
        enriched: list[WorkspaceMembership] = []
        for m in members:
            user = await self._repo.get_user_by_id(m.user_id)
            if user is not None:
                enriched.append(
                    m.model_copy(update={"email": user.email, "full_name": user.full_name})
                )
            else:
                enriched.append(m)
        return enriched

    async def add_member(
        self,
        ctx: AuthContext,
        workspace_id: str,
        *,
        user_email: str,
        role: WorkspaceRole,
    ) -> WorkspaceMembership:
        ws = await self._require_workspace_access(ctx, workspace_id, require_admin=True)
        target_user = await self._repo.get_user_by_email(user_email.strip().lower())
        if target_user is None:
            raise NotFoundError("No user account found with that email.")

        # Ensure tenant membership exists before granting workspace access
        tm = await self._repo.get_tenant_membership(ws.tenant_id, target_user.user_id)
        if tm is None:
            await self._repo.add_tenant_membership(
                TenantMembership(tenant_id=ws.tenant_id, user_id=target_user.user_id, role="member")
            )

        membership = await self._repo.add_workspace_membership(
            WorkspaceMembership(
                tenant_id=ws.tenant_id,
                workspace_id=ws.workspace_id,
                user_id=target_user.user_id,
                role=role,
            )
        )
        await self._audit.record(
            tenant_id=ws.tenant_id,
            workspace_id=ws.workspace_id,
            actor_user_id=ctx.user_id,
            action="workspace.member_added",
            resource_type="workspace_membership",
            resource_id=f"{ws.workspace_id}:{target_user.user_id}",
            trace_id=ctx.trace_id,
            metadata={"target_user_id": target_user.user_id, "role": role},
        )
        return membership

    async def remove_member(self, ctx: AuthContext, workspace_id: str, user_id: str) -> None:
        ws = await self._require_workspace_access(ctx, workspace_id, require_admin=True)
        removed = await self._repo.remove_workspace_membership(workspace_id, user_id)
        if not removed:
            raise NotFoundError("Workspace member not found.")
        await self._audit.record(
            tenant_id=ws.tenant_id,
            workspace_id=ws.workspace_id,
            actor_user_id=ctx.user_id,
            action="workspace.member_removed",
            resource_type="workspace_membership",
            resource_id=f"{ws.workspace_id}:{user_id}",
            trace_id=ctx.trace_id,
            metadata={"target_user_id": user_id},
        )
