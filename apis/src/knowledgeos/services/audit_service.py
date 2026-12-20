"""Audit event recording & scoped query service."""

from __future__ import annotations

from typing import Any
from uuid import uuid4

from knowledgeos.domain.errors import AuthorizationError
from knowledgeos.domain.events import DomainEvent
from knowledgeos.domain.models import AuditEvent, AuthContext
from knowledgeos.ports.events import EventBus
from knowledgeos.ports.repository import MetadataRepository


class AuditService:
    def __init__(self, repo: MetadataRepository, events: EventBus) -> None:
        self._repo = repo
        self._events = events

    async def record(
        self,
        *,
        tenant_id: str,
        actor_user_id: str,
        action: str,
        resource_type: str,
        resource_id: str,
        trace_id: str = "",
        workspace_id: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> AuditEvent:
        event = AuditEvent(
            event_id=f"aud_{uuid4().hex[:16]}",
            tenant_id=tenant_id,
            workspace_id=workspace_id,
            actor_user_id=actor_user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            trace_id=trace_id,
            metadata=metadata or {},
        )
        await self._repo.record_audit_event(event)
        await self._events.publish_event(
            DomainEvent(
                event_type=action,
                tenant_id=tenant_id,
                workspace_id=workspace_id,
                actor_id=actor_user_id,
                trace_id=trace_id,
                data={"resource_type": resource_type, "resource_id": resource_id},
            )
        )
        return event

    async def list_for_tenant(
        self,
        ctx: AuthContext,
        tenant_id: str,
        *,
        action: str | None = None,
        workspace_id: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[AuditEvent]:
        membership = await self._repo.get_tenant_membership(tenant_id, ctx.user_id)
        if membership is None or membership.role not in {
            "platform_admin",
            "tenant_admin",
            "auditor",
        }:
            raise AuthorizationError("You do not have permission to view audit events.")
        return await self._repo.list_audit_events(
            tenant_id,
            action=action,
            workspace_id=workspace_id,
            limit=min(max(limit, 1), 200),
            offset=max(offset, 0),
        )
