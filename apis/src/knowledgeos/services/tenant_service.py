"""Tenant & workspace creation / listing service with server-side RBAC."""

from __future__ import annotations

import re
from uuid import uuid4

from knowledgeos.domain.errors import AuthorizationError, NotFoundError
from knowledgeos.domain.models import (
    AuthContext,
    Tenant,
    TenantMembership,
    Workspace,
    WorkspaceMembership,
)
from knowledgeos.ports.repository import MetadataRepository
from knowledgeos.services.audit_service import AuditService


def _slugify(value: str) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "-", value.strip().lower()).strip("-")
    return cleaned or f"item-{uuid4().hex[:6]}"


class TenantService:
    def __init__(self, repo: MetadataRepository, audit: AuditService) -> None:
        self._repo = repo
        self._audit = audit

    async def create_tenant(
        self, ctx: AuthContext, *, name: str, slug: str | None = None
    ) -> Tenant:
        tenant = Tenant(
            tenant_id=f"ten_{uuid4().hex[:16]}",
            name=name.strip(),
            slug=_slugify(slug or name),
        )
        created = await self._repo.create_tenant(tenant)
        await self._repo.add_tenant_membership(
            TenantMembership(tenant_id=created.tenant_id, user_id=ctx.user_id, role="tenant_admin")
        )
        await self._audit.record(
            tenant_id=created.tenant_id,
            actor_user_id=ctx.user_id,
            action="tenant.created",
            resource_type="tenant",
            resource_id=created.tenant_id,
            trace_id=ctx.trace_id,
            metadata={"name": created.name, "slug": created.slug},
        )
        return created

    async def list_tenants(
        self, ctx: AuthContext, *, limit: int = 50, offset: int = 0
    ) -> list[Tenant]:
        return await self._repo.list_tenants_for_user(ctx.user_id, limit=limit, offset=offset)

    async def get_tenant(self, ctx: AuthContext, tenant_id: str) -> Tenant:
        membership = await self._repo.get_tenant_membership(tenant_id, ctx.user_id)
        if membership is None:
            raise AuthorizationError("You do not have permission to access this tenant.")
        tenant = await self._repo.get_tenant(tenant_id)
        if tenant is None:
            raise NotFoundError("Tenant not found.")
        return tenant

    async def create_workspace(
        self,
        ctx: AuthContext,
        tenant_id: str,
        *,
        name: str,
        slug: str | None = None,
        description: str = "",
        category: str = "general",
    ) -> Workspace:
        membership = await self._repo.get_tenant_membership(tenant_id, ctx.user_id)
        if membership is None or membership.role not in {"platform_admin", "tenant_admin"}:
            raise AuthorizationError("Only tenant administrators can create workspaces.")
        workspace = Workspace(
            workspace_id=f"wsp_{uuid4().hex[:16]}",
            tenant_id=tenant_id,
            name=name.strip(),
            slug=_slugify(slug or name),
            description=description.strip(),
            category=category.strip() or "general",
        )
        created = await self._repo.create_workspace(workspace)
        await self._repo.add_workspace_membership(
            WorkspaceMembership(
                tenant_id=tenant_id,
                workspace_id=created.workspace_id,
                user_id=ctx.user_id,
                role="workspace_admin",
            )
        )
        await self._audit.record(
            tenant_id=tenant_id,
            workspace_id=created.workspace_id,
            actor_user_id=ctx.user_id,
            action="workspace.created",
            resource_type="workspace",
            resource_id=created.workspace_id,
            trace_id=ctx.trace_id,
            metadata={"name": created.name, "slug": created.slug},
        )
        return created

    async def list_workspaces(
        self, ctx: AuthContext, tenant_id: str, *, limit: int = 50, offset: int = 0
    ) -> list[Workspace]:
        membership = await self._repo.get_tenant_membership(tenant_id, ctx.user_id)
        if membership is None:
            raise AuthorizationError("You do not have permission to access this tenant.")
        return await self._repo.list_workspaces_for_user(
            tenant_id, ctx.user_id, limit=limit, offset=offset
        )
