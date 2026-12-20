"""Document lifecycle routes (PRD §12 — 8 endpoints)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, File, Query, UploadFile, status

from knowledgeos.api.deps import get_container, get_current_context, get_document_service
from knowledgeos.api.schemas import (
    BulkUploadItemResult,
    BulkUploadResponse,
    CreateUploadSessionRequest,
    RegisterDocumentRequest,
)
from knowledgeos.container import Container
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


@router.post(
    "/workspaces/{workspace_id}/documents/upload",
    response_model=DocumentRecord,
    status_code=status.HTTP_201_CREATED,
)
async def upload_document_file(
    workspace_id: str,
    file: Annotated[UploadFile, File(...)],
    ctx: Annotated[AuthContext, Depends(get_current_context)],
    svc: Annotated[DocumentService, Depends(get_document_service)],
    container: Annotated[Container, Depends(get_container)],
) -> DocumentRecord:
    # Authorize workspace access BEFORE reading bytes or running OCR extraction.
    await svc.ensure_workspace_access(ctx, workspace_id, min_role="contributor")
    mime = file.content_type or "application/octet-stream"
    filename = file.filename or "upload.txt"
    is_binary_ocr = mime in {
        "application/pdf",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    } or filename.lower().endswith((".pdf", ".docx"))
    if is_binary_ocr:
        cfg = await container.repository().get_workspace_config(workspace_id)
        if cfg is not None and not cfg.ocr_enabled:
            from knowledgeos.domain.errors import KnowledgeOSError

            raise KnowledgeOSError("OCR is disabled for this workspace.")
    raw = await file.read()
    extracted = await container.ocr().extract(raw, mime_type=mime, filename=filename)
    return await svc.register_document(
        ctx,
        workspace_id,
        filename=filename,
        mime_type=mime,
        content=extracted.text,
    )


_MAX_BULK_FILES = 10
_MAX_FILE_BYTES = 25 * 1024 * 1024


@router.post(
    "/workspaces/{workspace_id}/documents/bulk-upload",
    response_model=BulkUploadResponse,
    status_code=status.HTTP_201_CREATED,
)
async def bulk_upload_documents(
    workspace_id: str,
    files: Annotated[list[UploadFile], File(...)],
    ctx: Annotated[AuthContext, Depends(get_current_context)],
    svc: Annotated[DocumentService, Depends(get_document_service)],
    container: Annotated[Container, Depends(get_container)],
) -> BulkUploadResponse:
    from knowledgeos.domain.errors import KnowledgeOSError

    # Authorize once up front BEFORE reading any file bytes or running OCR.
    await svc.ensure_workspace_access(ctx, workspace_id, min_role="contributor")
    if not files:
        raise KnowledgeOSError("At least one file is required.")
    if len(files) > _MAX_BULK_FILES:
        raise KnowledgeOSError(f"Bulk upload supports at most {_MAX_BULK_FILES} files per request.")

    cfg = await container.repository().get_workspace_config(workspace_id)
    ocr_allowed = True if cfg is None else cfg.ocr_enabled

    results: list[BulkUploadItemResult] = []
    succeeded = 0
    for f in files:
        fname = f.filename or "upload.txt"
        mime = f.content_type or "application/octet-stream"
        try:
            is_binary_ocr = mime in {
                "application/pdf",
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            } or fname.lower().endswith((".pdf", ".docx"))
            if is_binary_ocr and not ocr_allowed:
                raise KnowledgeOSError("OCR is disabled for this workspace.")
            raw = await f.read()
            if not raw or len(raw) > _MAX_FILE_BYTES:
                raise KnowledgeOSError(f"File size must be between 1 and {_MAX_FILE_BYTES} bytes.")
            extracted = await container.ocr().extract(raw, mime_type=mime, filename=fname)
            rec = await svc.register_document(
                ctx,
                workspace_id,
                filename=fname,
                mime_type=mime,
                content=extracted.text,
            )
            results.append(
                BulkUploadItemResult(filename=fname, status="created", document_id=rec.document_id)
            )
            succeeded += 1
        except Exception as exc:
            results.append(
                BulkUploadItemResult(filename=fname, status="failed", error=str(exc)[:240])
            )

    return BulkUploadResponse(
        total=len(files),
        succeeded=succeeded,
        failed=len(files) - succeeded,
        results=results,
    )


@router.get("/workspaces/{workspace_id}/documents", response_model=list[DocumentRecord])
async def list_documents(
    workspace_id: str,
    ctx: Annotated[AuthContext, Depends(get_current_context)],
    svc: Annotated[DocumentService, Depends(get_document_service)],
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> list[DocumentRecord]:
    return await svc.list_documents(ctx, workspace_id, limit=limit, offset=offset)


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
