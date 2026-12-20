"""External storage connector routes (DOC-10)."""

from __future__ import annotations

from typing import Annotated, cast

from fastapi import APIRouter, Depends, status

from knowledgeos.api.deps import (
    get_audit_service,
    get_container,
    get_current_context,
    get_document_service,
)
from knowledgeos.api.schemas import CreateConnectorRequest
from knowledgeos.container import Container
from knowledgeos.domain.models import (
    AuthContext,
    ConnectorSyncResult,
    ConnectorType,
    ExternalConnector,
)
from knowledgeos.services.audit_service import AuditService
from knowledgeos.services.connector_service import ConnectorService
from knowledgeos.services.document_service import DocumentService

router = APIRouter(tags=["connectors"])


def get_connector_service(
    container: Annotated[Container, Depends(get_container)],
    doc_svc: Annotated[DocumentService, Depends(get_document_service)],
    audit: Annotated[AuditService, Depends(get_audit_service)],
) -> ConnectorService:
    return ConnectorService(
        repo=container.repository(),
        doc_svc=doc_svc,
        ocr=container.ocr(),
        audit=audit,
    )


@router.post(
    "/workspaces/{workspace_id}/connectors",
    response_model=ExternalConnector,
    status_code=status.HTTP_201_CREATED,
)
async def create_connector(
    workspace_id: str,
    payload: CreateConnectorRequest,
    ctx: Annotated[AuthContext, Depends(get_current_context)],
    svc: Annotated[ConnectorService, Depends(get_connector_service)],
) -> ExternalConnector:
    return await svc.create_connector(
        ctx,
        workspace_id,
        name=payload.name,
        connector_type=cast(ConnectorType, payload.connector_type),
        config=dict(payload.config),
    )


@router.get("/workspaces/{workspace_id}/connectors", response_model=list[ExternalConnector])
async def list_connectors(
    workspace_id: str,
    ctx: Annotated[AuthContext, Depends(get_current_context)],
    svc: Annotated[ConnectorService, Depends(get_connector_service)],
) -> list[ExternalConnector]:
    return await svc.list_connectors(ctx, workspace_id)


@router.delete("/connectors/{connector_id}")
async def delete_connector(
    connector_id: str,
    ctx: Annotated[AuthContext, Depends(get_current_context)],
    svc: Annotated[ConnectorService, Depends(get_connector_service)],
) -> dict[str, object]:
    return await svc.delete_connector(ctx, connector_id)


@router.post("/connectors/{connector_id}/sync", response_model=ConnectorSyncResult)
async def sync_connector(
    connector_id: str,
    ctx: Annotated[AuthContext, Depends(get_current_context)],
    svc: Annotated[ConnectorService, Depends(get_connector_service)],
) -> ConnectorSyncResult:
    return await svc.sync_connector(ctx, connector_id)
