"""Knowledge Assistant query, evidence search, and feedback service (PRD §9 & §12)."""

from __future__ import annotations

import asyncio
from time import perf_counter
from uuid import uuid4

from knowledgeos.domain.errors import AuthorizationError, KnowledgeOSError, NotFoundError
from knowledgeos.domain.models import (
    AuthContext,
    Citation,
    CrossWorkspaceCitation,
    FeedbackRating,
    QueryFeedback,
    QueryRecord,
    RetrievalMode,
    TenantScope,
    UsageRecord,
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
        if ws.status == "archived":
            raise KnowledgeOSError("Workspace is archived; queries are disabled.")
        ws_cfg = await self._repo.get_workspace_config(ws.workspace_id)
        effective_mode: RetrievalMode = mode
        llm_alias = ws_cfg.llm_model_alias if ws_cfg else "kos-chat-free"
        scope = TenantScope(
            tenant_id=ws.tenant_id, workspace_id=ws.workspace_id, trace_id=ctx.trace_id
        )
        t0 = perf_counter()
        res = await self._rag.query(scope, question, mode=effective_mode)
        latency_ms = int((perf_counter() - t0) * 1000)
        verified_citations = await self._filter_authorized_citations(ws.workspace_id, res.citations)

        record = QueryRecord(
            query_id=f"qry_{uuid4().hex[:16]}",
            tenant_id=ws.tenant_id,
            workspace_id=ws.workspace_id,
            user_id=ctx.user_id,
            question=question.strip(),
            mode=effective_mode,
            answer=res.answer,
            citations=verified_citations,
            evidence_count=len(verified_citations) if verified_citations else res.evidence_count,
            insufficient_evidence=res.insufficient_evidence,
            trace_id=ctx.trace_id,
        )
        await self._repo.save_query_record(record)
        prompt_est = max(1, len(question.split()) * 2)
        comp_est = max(1, len(res.answer.split()) * 2)
        # Lightweight per-1K token estimate (free-tier routes remain $0.0)
        rates_per_1k: dict[str, tuple[float, float]] = {
            "kos-chat-openai": (0.00015, 0.0006),
            "kos-chat-azure": (0.00015, 0.0006),
            "kos-chat-anthropic": (0.003, 0.015),
        }
        in_rate, out_rate = rates_per_1k.get(llm_alias, (0.0, 0.0))
        est_cost = round((prompt_est / 1000.0) * in_rate + (comp_est / 1000.0) * out_rate, 6)
        await self._repo.record_usage(
            UsageRecord(
                usage_id=f"usg_{uuid4().hex[:16]}",
                tenant_id=ws.tenant_id,
                workspace_id=ws.workspace_id,
                user_id=ctx.user_id,
                operation="query",
                provider="litellm",
                model=llm_alias,
                prompt_tokens=prompt_est,
                completion_tokens=comp_est,
                latency_ms=latency_ms,
                estimated_cost_usd=est_cost,
                trace_id=ctx.trace_id,
            )
        )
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

    async def search_cross_workspace(
        self,
        ctx: AuthContext,
        tenant_id: str,
        *,
        query: str,
        workspace_ids: list[str] | None = None,
        mode: RetrievalMode = "hybrid",
        limit: int = 20,
    ) -> list[CrossWorkspaceCitation]:
        tm = await self._repo.get_tenant_membership(tenant_id, ctx.user_id)
        if tm is None:
            raise AuthorizationError("You do not belong to this tenant.")
        is_tenant_admin = tm.role in {"platform_admin", "tenant_admin"}

        if workspace_ids is not None:
            candidates: list[Workspace] = []
            for ws_id in workspace_ids:
                ws = await self._repo.get_workspace(ws_id)
                if ws is None or ws.tenant_id != tenant_id:
                    raise AuthorizationError(
                        "Cross-workspace search may only target authorized workspaces "
                        "within this tenant."
                    )
                if not is_tenant_admin:
                    wm = await self._repo.get_workspace_membership(ws_id, ctx.user_id)
                    if wm is None:
                        raise AuthorizationError(f"Not authorized to search workspace '{ws_id}'.")
                if ws.status != "archived":
                    candidates.append(ws)
        else:
            all_ws = await self._repo.list_workspaces_for_user(
                tenant_id, ctx.user_id, limit=200, offset=0
            )
            candidates = [ws for ws in all_ws if ws.status != "archived"]

        async def _query_one(ws: Workspace) -> list[CrossWorkspaceCitation]:
            scope = TenantScope(
                tenant_id=ws.tenant_id, workspace_id=ws.workspace_id, trace_id=ctx.trace_id
            )
            res = await self._rag.query(scope, query, mode=mode)
            filtered = await self._filter_authorized_citations(ws.workspace_id, res.citations)
            return [
                CrossWorkspaceCitation(
                    document_id=c.document_id,
                    snippet=c.snippet,
                    score=c.score,
                    location=c.location,
                    workspace_id=ws.workspace_id,
                    workspace_name=ws.name,
                )
                for c in filtered
            ]

        nested = await asyncio.gather(*(_query_one(ws) for ws in candidates))
        combined = [item for group in nested for item in group]
        combined.sort(key=lambda c: c.score if c.score is not None else -1.0, reverse=True)
        await self._audit.record(
            tenant_id=tenant_id,
            workspace_id=None,
            actor_user_id=ctx.user_id,
            action="query.cross_workspace_search",
            resource_type="tenant",
            resource_id=tenant_id,
            trace_id=ctx.trace_id,
            metadata={
                "mode": mode,
                "workspace_count": len(candidates),
                "result_count": len(combined),
            },
        )
        return combined[: max(1, min(limit, 50))]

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
