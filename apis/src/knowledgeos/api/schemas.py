"""Pydantic v2 API request/response schemas (PRD §12)."""

from __future__ import annotations

from pydantic import BaseModel, EmailStr, Field

from knowledgeos.domain.models import FeedbackRating, RetrievalMode, User, WorkspaceRole


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(default="", max_length=200)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: User


class CreateTenantRequest(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    slug: str | None = Field(default=None, max_length=120)


class CreateWorkspaceRequest(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    slug: str | None = Field(default=None, max_length=120)
    description: str = Field(default="", max_length=1000)
    category: str = Field(default="general", max_length=64)


class UpdateWorkspaceRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=200)
    description: str | None = Field(default=None, max_length=1000)
    category: str | None = Field(default=None, max_length=64)
    status: str | None = Field(default=None, max_length=32)


class AddMemberRequest(BaseModel):
    email: EmailStr
    role: WorkspaceRole = "reader"


class CreateUploadSessionRequest(BaseModel):
    filename: str = Field(min_length=1, max_length=255)
    mime_type: str = Field(default="text/plain", max_length=128)
    size_bytes: int = Field(gt=0)


class RegisterDocumentRequest(BaseModel):
    filename: str = Field(min_length=1, max_length=255)
    mime_type: str = Field(default="text/plain", max_length=128)
    content: str = Field(default="")
    document_id: str | None = Field(default=None, max_length=64)
    checksum_sha256: str | None = Field(default=None, max_length=128)


class AskQueryRequest(BaseModel):
    question: str = Field(min_length=2, max_length=2000)
    mode: RetrievalMode = "hybrid"


class SearchEvidenceRequest(BaseModel):
    query: str = Field(min_length=2, max_length=2000)
    mode: RetrievalMode = "hybrid"


class SubmitFeedbackRequest(BaseModel):
    rating: FeedbackRating
    comment: str = Field(default="", max_length=1000)


class UpdateWorkspaceConfigRequest(BaseModel):
    default_retrieval_mode: RetrievalMode = "hybrid"
    llm_model_alias: str = Field(default="kos-chat-free", min_length=1, max_length=120)
    embedding_model_alias: str = Field(default="kos-embed-free", min_length=1, max_length=120)
    ocr_enabled: bool = True
    retention_days: int = Field(default=365, ge=1, le=3650)


class CrossWorkspaceSearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    workspace_ids: list[str] | None = None
    mode: RetrievalMode = "hybrid"
    limit: int = Field(default=20, ge=1, le=50)


class BulkUploadItemResult(BaseModel):
    filename: str
    status: str  # "created" | "failed"
    document_id: str | None = None
    error: str | None = None


class BulkUploadResponse(BaseModel):
    total: int
    succeeded: int
    failed: int
    results: list[BulkUploadItemResult]


class CreateConnectorRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    connector_type: str = Field(pattern="^(s3_prefix|https_url)$")
    config: dict[str, object] = Field(default_factory=dict)
