"""Knowledge Assistant query, evidence search, and feedback service (PRD §9 & §12)."""

from __future__ import annotations

from uuid import uuid4

from knowledgeos.domain.errors import AuthorizationError, NotFoundError
from knowledgeos.domain.models import (
    AuthContext,
    Citation,
    FeedbackRating,
    QueryFeedback,
    QueryRecord,
    RetrievalMode,
    TenantScope,
    Workspace,
)
from knowledgeos.ports.rag import RAGStore
from knowledgeos.ports.repository import MetadataRepository
from knowledgeos.services.audit_service import AuditService


class QueryService:
    def __init__(
        self,
        repo: MetadataRepository,
        rag: RAGStore,
        audit: AuditService,
    ) -> None:
        self._repo = repo
        self._rag = rag
        self._audit = audit

    async def _require_ws_reader(self, ctx: AuthContext, workspace_id: str) -> Workspace:
        ws = await self._repo.get_workspace(workspace_id)
        if ws is None:
            raise NotFoundError("Workspace not found.")
        tm = await self._repo.get_tenant_membership(ws.tenant_id, ctx.user_id)
        if tm is not None and tm.role in {"platform_admin", "tenant_admin"}:
            return ws
        wm = await self._repo.get_workspace_membership(workspace_id, ctx.user_id)
        if wm is None:
            raise AuthorizationError("You do not have permission to query this workspace.")
        return ws

    async def _filter_authorized_citations(
        self, workspace_id: str, citations: list[Citation]
    ) -> list[Citation]:
        if not citations:
            return []
        docs = await self._repo.list_document_records(workspace_id)
        allowed_ids = {d.document_id for d in docs}
        return [c for c in citations if c.document_id in allowed_ids]

    async def ask(
        self,
        ctx: AuthContext,
        workspace_id: str,
        *,
        question: str,
        mode: RetrievalMode = "hybrid",
    ) -> QueryRecord:
        ws = await self._require_ws_reader(ctx, workspace_id)
        scope = TenantScope(
            tenant_id=ws.tenant_id, workspace_id=ws.workspace_id, trace_id=ctx.trace_id
        )
        res = await self._rag.query(scope, question, mode=mode)
        verified_citations = await self._filter_authorized_citations(ws.workspace_id, res.citations)

        record = QueryRecord(
            query_id=f"qry_{uuid4().hex[:16]}",
            tenant_id=ws.tenant_id,
            workspace_id=ws.workspace_id,
            user_id=ctx.user_id,
            question=question.strip(),
            mode=mode,
            answer=res.answer,
            citations=verified_citations,
            evidence_count=len(verified_citations) if verified_citations else res.evidence_count,
            insufficient_evidence=res.insufficient_evidence,
            trace_id=ctx.trace_id,
        )
        await self._repo.save_query_record(record)
        await self._audit.record(
            tenant_id=ws.tenant_id,
            workspace_id=ws.workspace_id,
            actor_user_id=ctx.user_id,
            action="query.executed",
            resource_type="query",
            resource_id=record.query_id,
            trace_id=ctx.trace_id,
            metadata={"mode": mode, "insufficient_evidence": record.insufficient_evidence},
        )
        return record

    async def search_evidence(
        self,
        ctx: AuthContext,
        workspace_id: str,
        *,
        query: str,
        mode: RetrievalMode = "hybrid",
    ) -> list[Citation]:
        ws = await self._require_ws_reader(ctx, workspace_id)
        scope = TenantScope(
            tenant_id=ws.tenant_id, workspace_id=ws.workspace_id, trace_id=ctx.trace_id
        )
        res = await self._rag.query(scope, query, mode=mode)
        return await self._filter_authorized_citations(ws.workspace_id, res.citations)

    async def get_query(self, ctx: AuthContext, query_id: str) -> QueryRecord:
        record = await self._repo.get_query_record(query_id)
        if record is None:
            raise NotFoundError("Query record not found.")
        await self._require_ws_reader(ctx, record.workspace_id)
        return record

    async def list_queries(
        self, ctx: AuthContext, workspace_id: str, *, limit: int = 50
    ) -> list[QueryRecord]:
        await self._require_ws_reader(ctx, workspace_id)
        return await self._repo.list_query_records(workspace_id, limit=min(max(limit, 1), 100))

    async def submit_feedback(
        self,
        ctx: AuthContext,
        query_id: str,
        *,
        rating: FeedbackRating,
        comment: str = "",
    ) -> QueryFeedback:
        record = await self.get_query(ctx, query_id)
        fb = QueryFeedback(
            feedback_id=f"fbk_{uuid4().hex[:16]}",
            query_id=record.query_id,
            tenant_id=record.tenant_id,
            workspace_id=record.workspace_id,
            user_id=ctx.user_id,
            rating=rating,
            comment=comment.strip(),
        )
        return await self._repo.save_query_feedback(fb)
