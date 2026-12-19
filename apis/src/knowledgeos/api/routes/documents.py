"""Document lifecycle routes (PRD §12 — 8 endpoints)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, status

from knowledgeos.api.deps import get_current_context, get_document_service
from knowledgeos.api.schemas import CreateUploadSessionRequest, RegisterDocumentRequest
from knowledgeos.domain.models import AuthContext, DocumentRecord, UploadSession
from knowledgeos.services.document_service import DocumentService

router = APIRouter(tags=["documents"])


@router.post(
    "/workspaces/{workspace_id}/documents/upload-session",
    response_model=UploadSession,
    status_code=status.HTTP_201_CREATED,
)
async def create_upload_session(
    workspace_id: str,
    payload: CreateUploadSessionRequest,
    ctx: Annotated[AuthContext, Depends(get_current_context)],
    svc: Annotated[DocumentService, Depends(get_document_service)],
) -> UploadSession:
    return await svc.create_upload_session(
        ctx,
        workspace_id,
        filename=payload.filename,
        mime_type=payload.mime_type,
        size_bytes=payload.size_bytes,
    )


@router.post(
    "/workspaces/{workspace_id}/documents",
    response_model=DocumentRecord,
    status_code=status.HTTP_201_CREATED,
)
async def register_document(
    workspace_id: str,
    payload: RegisterDocumentRequest,
    ctx: Annotated[AuthContext, Depends(get_current_context)],
    svc: Annotated[DocumentService, Depends(get_document_service)],
) -> DocumentRecord:
    return await svc.register_document(
        ctx,
        workspace_id,
        filename=payload.filename,
        mime_type=payload.mime_type,
        content=payload.content,
        document_id=payload.document_id,
        checksum_sha256=payload.checksum_sha256,
    )


@router.get("/workspaces/{workspace_id}/documents", response_model=list[DocumentRecord])
async def list_documents(
    workspace_id: str,
    ctx: Annotated[AuthContext, Depends(get_current_context)],
    svc: Annotated[DocumentService, Depends(get_document_service)],
) -> list[DocumentRecord]:
    return await svc.list_documents(ctx, workspace_id)


@router.get("/documents/{document_id}", response_model=DocumentRecord)
async def get_document(
    document_id: str,
    ctx: Annotated[AuthContext, Depends(get_current_context)],
    svc: Annotated[DocumentService, Depends(get_document_service)],
) -> DocumentRecord:
    return await svc.get_document(ctx, document_id)


@router.get("/documents/{document_id}/status")
async def get_document_status(
    document_id: str,
    ctx: Annotated[AuthContext, Depends(get_current_context)],
    svc: Annotated[DocumentService, Depends(get_document_service)],
) -> dict[str, object]:
    doc = await svc.get_document(ctx, document_id)
    return {
        "document_id": doc.document_id,
        "status": doc.status,
        "version": doc.version,
        "error_message": doc.error_message,
        "updated_at": doc.updated_at.isoformat(),
    }


@router.post("/documents/{document_id}/retry", response_model=DocumentRecord)
async def retry_document(
    document_id: str,
    ctx: Annotated[AuthContext, Depends(get_current_context)],
    svc: Annotated[DocumentService, Depends(get_document_service)],
) -> DocumentRecord:
    return await svc.retry_document(ctx, document_id)


@router.post("/documents/{document_id}/reprocess", response_model=DocumentRecord)
async def reprocess_document(
    document_id: str,
    ctx: Annotated[AuthContext, Depends(get_current_context)],
    svc: Annotated[DocumentService, Depends(get_document_service)],
) -> DocumentRecord:
    return await svc.reprocess_document(ctx, document_id)


@router.delete("/documents/{document_id}", response_model=DocumentRecord)
async def delete_document(
    document_id: str,
    ctx: Annotated[AuthContext, Depends(get_current_context)],
    svc: Annotated[DocumentService, Depends(get_document_service)],
) -> DocumentRecord:
    return await svc.delete_document(ctx, document_id)
