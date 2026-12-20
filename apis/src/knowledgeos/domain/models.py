"""Pure domain models shared across ports, adapters, probes, and future API/workers."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

from knowledgeos.domain.namespace import build_workspace_namespace

RetrievalMode = Literal["vector", "graph", "hybrid"]


class TenantScope(BaseModel):
    """Trusted tenant/workspace scope passed into every backend operation."""

    tenant_id: str
    workspace_id: str
    trace_id: str = ""

    @property
    def namespace(self) -> str:
        return build_workspace_namespace(self.tenant_id, self.workspace_id)


class DocumentMetadata(BaseModel):
    """Relational metadata record for a document (RDS Postgres / DynamoDB)."""

    document_id: str
    tenant_id: str
    workspace_id: str
    filename: str
    mime_type: str
    size_bytes: int
    checksum_sha256: str
    object_key: str
    status: str = "queued"
    version: int = 1
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class ExtractedDocument(BaseModel):
    """Normalized text extracted from a document by an OCRProvider."""

    text: str
    page_count: int = 1
    metadata: dict[str, Any] = Field(default_factory=dict)
    provider: str = ""


class IngestResult(BaseModel):
    document_id: str
    namespace: str
    status: Literal["indexed", "skipped", "failed"]
    detail: str = ""


class Citation(BaseModel):
    document_id: str
    snippet: str
    score: float | None = None
    location: dict[str, Any] = Field(default_factory=dict)


class QueryResult(BaseModel):
    namespace: str
    mode: RetrievalMode
    answer: str
    citations: list[Citation] = Field(default_factory=list)
    evidence_count: int = 0
    insufficient_evidence: bool = False


class DeleteResult(BaseModel):
    document_id: str
    namespace: str
    deleted: bool
    verified_clean: bool
    detail: str = ""


class CapabilityReport(BaseModel):
    adapter: str
    mode: str
    version: str
    supported_modes: list[str]
    supports_namespace_isolation: bool
    supports_granular_delete: bool
    extra: dict[str, Any] = Field(default_factory=dict)


class StoreInspection(BaseModel):
    namespace: str
    document_ids: list[str] = Field(default_factory=list)
    raw_keys: list[str] = Field(default_factory=list)
    snippet_samples: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Phase 1 — Identity, Tenant, Workspace, RBAC & Audit Models (PRD §3, §11)
# ---------------------------------------------------------------------------

TenantRole = Literal["platform_admin", "tenant_admin", "auditor", "member"]
WorkspaceRole = Literal["workspace_admin", "contributor", "reader", "auditor"]


class User(BaseModel):
    user_id: str
    email: str
    full_name: str = ""
    status: str = "active"
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class UserWithSecret(User):
    password_hash: str


class Tenant(BaseModel):
    tenant_id: str
    name: str
    slug: str
    status: str = "active"
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class TenantMembership(BaseModel):
    tenant_id: str
    user_id: str
    role: TenantRole
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class Workspace(BaseModel):
    workspace_id: str
    tenant_id: str
    name: str
    slug: str
    description: str = ""
    category: str = "general"
    status: str = "active"
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class WorkspaceMembership(BaseModel):
    tenant_id: str
    workspace_id: str
    user_id: str
    role: WorkspaceRole
    email: str = ""
    full_name: str = ""
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class AuthContext(BaseModel):
    """Trusted server-side identity & request context (never accepted from client)."""

    user_id: str
    email: str
    full_name: str = ""
    trace_id: str = ""


class AuditEvent(BaseModel):
    event_id: str
    tenant_id: str
    workspace_id: str | None = None
    actor_user_id: str
    action: str
    resource_type: str
    resource_id: str
    trace_id: str = ""
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


# ---------------------------------------------------------------------------
# Phase 2 & 3 — Document Lifecycle, Queries, Feedback & Analytics (PRD §8, §9, §12)
# ---------------------------------------------------------------------------

DocumentStatus = Literal[
    "uploaded",
    "queued",
    "processing",
    "indexed",
    "retry_wait",
    "failed",
    "deleting",
    "deleted",
]


class UploadSession(BaseModel):
    upload_id: str
    tenant_id: str
    workspace_id: str
    document_id: str
    filename: str
    mime_type: str
    size_bytes: int
    object_key: str
    upload_url: str = ""
    expires_in_seconds: int = 900


class DocumentRecord(BaseModel):
    document_id: str
    tenant_id: str
    workspace_id: str
    filename: str
    mime_type: str
    size_bytes: int
    checksum_sha256: str
    object_key: str
    status: DocumentStatus = "queued"
    error_message: str = ""
    version: int = 1
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


FeedbackRating = Literal["up", "down"]


class QueryRecord(BaseModel):
    query_id: str
    tenant_id: str
    workspace_id: str
    user_id: str
    question: str
    mode: RetrievalMode
    answer: str
    citations: list[Citation] = Field(default_factory=list)
    evidence_count: int = 0
    insufficient_evidence: bool = False
    trace_id: str = ""
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class QueryFeedback(BaseModel):
    feedback_id: str
    query_id: str
    tenant_id: str
    workspace_id: str
    user_id: str
    rating: FeedbackRating
    comment: str = ""
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class WorkspaceAnalytics(BaseModel):
    workspace_id: str
    tenant_id: str
    total_documents: int = 0
    documents_by_status: dict[str, int] = Field(default_factory=dict)
    total_queries: int = 0
    insufficient_evidence_queries: int = 0
    feedback_up: int = 0
    feedback_down: int = 0


# ---------------------------------------------------------------------------
# Phase 4 — Governance: Versions, Workspace Config, Usage & Cost (PRD §4.5, §11)
# ---------------------------------------------------------------------------


class DocumentVersion(BaseModel):
    version_id: str
    document_id: str
    tenant_id: str
    workspace_id: str
    version_number: int
    object_key: str
    checksum_sha256: str
    size_bytes: int
    status: DocumentStatus = "indexed"
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class WorkspaceKnowledgeConfig(BaseModel):
    workspace_id: str
    tenant_id: str
    default_retrieval_mode: RetrievalMode = "hybrid"
    llm_model_alias: str = "kos-chat-free"
    embedding_model_alias: str = "kos-embed-free"
    ocr_enabled: bool = True
    retention_days: int = 365
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class UsageRecord(BaseModel):
    usage_id: str
    tenant_id: str
    workspace_id: str | None = None
    user_id: str
    operation: str  # query | ingest | search
    provider: str
    model: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    latency_ms: int = 0
    estimated_cost_usd: float = 0.0
    trace_id: str = ""
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class UsageSummary(BaseModel):
    tenant_id: str
    total_operations: int = 0
    total_prompt_tokens: int = 0
    total_completion_tokens: int = 0
    total_estimated_cost_usd: float = 0.0
    by_operation: dict[str, int] = Field(default_factory=dict)
    avg_latency_ms: float = 0.0


# ---------------------------------------------------------------------------
# Phase 5 (Top-3 Completion) — Cross-Workspace Search & External Connectors
# ---------------------------------------------------------------------------

ConnectorType = Literal["s3_prefix", "https_url"]


class CrossWorkspaceCitation(Citation):
    workspace_id: str
    workspace_name: str


class ExternalConnector(BaseModel):
    connector_id: str
    tenant_id: str
    workspace_id: str
    name: str
    connector_type: ConnectorType
    config: dict[str, Any] = Field(default_factory=dict)
    status: Literal["active", "paused", "error"] = "active"
    last_synced_at: datetime | None = None
    last_error: str = ""
    created_by: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class ConnectorSyncResult(BaseModel):
    connector_id: str
    fetched: int = 0
    ingested: int = 0
    failed: int = 0
    errors: list[str] = Field(default_factory=list)
