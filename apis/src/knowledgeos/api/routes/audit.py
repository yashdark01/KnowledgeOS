"""Tenant-scoped audit event search routes (PRD §12)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from knowledgeos.api.deps import get_audit_service, get_current_context
from knowledgeos.domain.models import AuditEvent, AuthContext
from knowledgeos.services.audit_service import AuditService

router = APIRouter(prefix="/tenants", tags=["audit"])


@router.get("/{tenant_id}/audit-events", response_model=list[AuditEvent])
async def list_audit_events(
    tenant_id: str,
    ctx: Annotated[AuthContext, Depends(get_current_context)],
    audit: Annotated[AuditService, Depends(get_audit_service)],
    limit: int = Query(default=100, ge=1, le=200),
) -> list[AuditEvent]:
    return await audit.list_for_tenant(ctx, tenant_id, limit=limit)
