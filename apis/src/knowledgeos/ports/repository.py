"""Metadata repository port (Supabase PG / AWS RDS PostgreSQL / DynamoDB / in-memory)."""

from __future__ import annotations

from typing import Protocol

from knowledgeos.domain.models import (
    AuditEvent,
    DocumentRecord,
    DocumentVersion,
    ExternalConnector,
    QueryFeedback,
    QueryRecord,
    Tenant,
    TenantMembership,
    UsageRecord,
    UsageSummary,
    User,
    UserWithSecret,
    Workspace,
    WorkspaceAnalytics,
    WorkspaceKnowledgeConfig,
    WorkspaceMembership,
)


class MetadataRepository(Protocol):
    # Users (Phase 1)
    async def create_user(self, user: UserWithSecret) -> User: ...

    async def get_user_by_email(self, email: str) -> UserWithSecret | None: ...

    async def get_user_by_id(self, user_id: str) -> User | None: ...

    # Tenants & memberships (Phase 1)
    async def create_tenant(self, tenant: Tenant) -> Tenant: ...

    async def get_tenant(self, tenant_id: str) -> Tenant | None: ...

    async def list_tenants_for_user(
        self, user_id: str, *, limit: int = 50, offset: int = 0
    ) -> list[Tenant]: ...

    async def add_tenant_membership(self, membership: TenantMembership) -> TenantMembership: ...

    async def get_tenant_membership(
        self, tenant_id: str, user_id: str
    ) -> TenantMembership | None: ...

    # Workspaces & memberships (Phase 1)
    async def create_workspace(self, workspace: Workspace) -> Workspace: ...

    async def get_workspace(self, workspace_id: str) -> Workspace | None: ...

    async def update_workspace(self, workspace: Workspace) -> Workspace: ...

    async def list_workspaces_for_user(
        self, tenant_id: str, user_id: str, *, limit: int = 50, offset: int = 0
    ) -> list[Workspace]: ...

    async def add_workspace_membership(
        self, membership: WorkspaceMembership
    ) -> WorkspaceMembership: ...

    async def get_workspace_membership(
        self, workspace_id: str, user_id: str
    ) -> WorkspaceMembership | None: ...

    async def list_workspace_members(self, workspace_id: str) -> list[WorkspaceMembership]: ...

    async def remove_workspace_membership(self, workspace_id: str, user_id: str) -> bool: ...

    # Audit events (Phase 1)
    async def record_audit_event(self, event: AuditEvent) -> AuditEvent: ...

    async def list_audit_events(
        self,
        tenant_id: str,
        *,
        action: str | None = None,
        workspace_id: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[AuditEvent]: ...

    # Documents (Phase 2)
    async def create_document_record(self, record: DocumentRecord) -> DocumentRecord: ...

    async def get_document_record(self, document_id: str) -> DocumentRecord | None: ...

    async def list_document_records(
        self, workspace_id: str, *, limit: int = 50, offset: int = 0
    ) -> list[DocumentRecord]: ...

    async def update_document_record(self, record: DocumentRecord) -> DocumentRecord: ...

    # Queries, feedback & analytics (Phase 3)
    async def save_query_record(self, record: QueryRecord) -> QueryRecord: ...

    async def get_query_record(self, query_id: str) -> QueryRecord | None: ...

    async def list_query_records(
        self, workspace_id: str, *, limit: int = 50
    ) -> list[QueryRecord]: ...

    async def save_query_feedback(self, feedback: QueryFeedback) -> QueryFeedback: ...

    async def get_workspace_analytics(
        self, tenant_id: str, workspace_id: str
    ) -> WorkspaceAnalytics: ...

    # Governance (Phase 4)
    async def add_document_version(self, version: DocumentVersion) -> DocumentVersion: ...

    async def list_document_versions(self, document_id: str) -> list[DocumentVersion]: ...

    async def get_workspace_config(self, workspace_id: str) -> WorkspaceKnowledgeConfig | None: ...

    async def upsert_workspace_config(
        self, config: WorkspaceKnowledgeConfig
    ) -> WorkspaceKnowledgeConfig: ...

    async def record_usage(self, record: UsageRecord) -> UsageRecord: ...

    async def get_usage_summary(self, tenant_id: str) -> UsageSummary: ...

    # External storage connectors (DOC-10)
    async def create_connector(self, connector: ExternalConnector) -> ExternalConnector: ...

    async def get_connector(self, connector_id: str) -> ExternalConnector | None: ...

    async def list_connectors(self, workspace_id: str) -> list[ExternalConnector]: ...

    async def update_connector(self, connector: ExternalConnector) -> ExternalConnector: ...

    async def delete_connector(self, connector_id: str) -> bool: ...

    async def aclose(self) -> None: ...
