"""Knowledge Assistant query, evidence search, and feedback routes (PRD §12)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from knowledgeos.api.deps import get_current_context, get_query_service
from knowledgeos.api.schemas import (
    AskQueryRequest,
    SearchEvidenceRequest,
    SubmitFeedbackRequest,
)
from knowledgeos.domain.models import AuthContext, Citation, QueryFeedback, QueryRecord
from knowledgeos.services.query_service import QueryService

router = APIRouter(tags=["queries"])


@router.post(
    "/workspaces/{workspace_id}/queries",
    response_model=QueryRecord,
    status_code=status.HTTP_201_CREATED,
)
async def ask_query(
    workspace_id: str,
    payload: AskQueryRequest,
    ctx: Annotated[AuthContext, Depends(get_current_context)],
    svc: Annotated[QueryService, Depends(get_query_service)],
) -> QueryRecord:
    return await svc.ask(ctx, workspace_id, question=payload.question, mode=payload.mode)


@router.get("/workspaces/{workspace_id}/queries", response_model=list[QueryRecord])
async def list_queries(
    workspace_id: str,
    ctx: Annotated[AuthContext, Depends(get_current_context)],
    svc: Annotated[QueryService, Depends(get_query_service)],
    limit: int = Query(default=50, ge=1, le=100),
) -> list[QueryRecord]:
    return await svc.list_queries(ctx, workspace_id, limit=limit)


@router.get("/queries/{query_id}", response_model=QueryRecord)
async def get_query(
    query_id: str,
    ctx: Annotated[AuthContext, Depends(get_current_context)],
    svc: Annotated[QueryService, Depends(get_query_service)],
) -> QueryRecord:
    return await svc.get_query(ctx, query_id)


@router.post(
    "/queries/{query_id}/feedback",
    response_model=QueryFeedback,
    status_code=status.HTTP_201_CREATED,
)
async def submit_feedback(
    query_id: str,
    payload: SubmitFeedbackRequest,
    ctx: Annotated[AuthContext, Depends(get_current_context)],
    svc: Annotated[QueryService, Depends(get_query_service)],
) -> QueryFeedback:
    return await svc.submit_feedback(ctx, query_id, rating=payload.rating, comment=payload.comment)


@router.post("/workspaces/{workspace_id}/search", response_model=list[Citation])
async def search_evidence(
    workspace_id: str,
    payload: SearchEvidenceRequest,
    ctx: Annotated[AuthContext, Depends(get_current_context)],
    svc: Annotated[QueryService, Depends(get_query_service)],
) -> list[Citation]:
    return await svc.search_evidence(ctx, workspace_id, query=payload.query, mode=payload.mode)
