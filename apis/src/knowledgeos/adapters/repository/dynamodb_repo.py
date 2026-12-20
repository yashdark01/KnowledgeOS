"""AWS DynamoDB metadata repository adapter (optional NoSQL swap; IAM role auth)."""

from __future__ import annotations

from knowledgeos.domain.errors import ProviderNotConfiguredError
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


class DynamoDBMetadataRepo:
    def __init__(self, *, table_name: str, region: str = "us-east-1") -> None:
        if not table_name:
            raise ProviderNotConfiguredError(
                "AWS_DYNAMODB_TABLE_NAME is required for dynamodb repository."
            )
        self._table_name = table_name
        self._region = region

    def _not_implemented(self) -> None:
        raise NotImplementedError("Wire boto3 DynamoDB table calls when DynamoDB is enabled.")

    async def create_user(self, user: UserWithSecret) -> User:
        self._not_implemented()
        raise AssertionError("unreachable")

    async def get_user_by_email(self, email: str) -> UserWithSecret | None:
        self._not_implemented()
        return None

    async def get_user_by_id(self, user_id: str) -> User | None:
        self._not_implemented()
        return None

    async def create_tenant(self, tenant: Tenant) -> Tenant:
        self._not_implemented()
        raise AssertionError("unreachable")

    async def get_tenant(self, tenant_id: str) -> Tenant | None:
        self._not_implemented()
        return None

    async def list_tenants_for_user(
        self, user_id: str, *, limit: int = 50, offset: int = 0
    ) -> list[Tenant]:
        self._not_implemented()
        return []

    async def add_tenant_membership(self, membership: TenantMembership) -> TenantMembership:
        self._not_implemented()
        raise AssertionError("unreachable")

    async def get_tenant_membership(self, tenant_id: str, user_id: str) -> TenantMembership | None:
        self._not_implemented()
        return None

    async def create_workspace(self, workspace: Workspace) -> Workspace:
        self._not_implemented()
        raise AssertionError("unreachable")

    async def get_workspace(self, workspace_id: str) -> Workspace | None:
        self._not_implemented()
        return None

    async def update_workspace(self, workspace: Workspace) -> Workspace:
        self._not_implemented()
        raise AssertionError("unreachable")

    async def list_workspaces_for_user(
        self, tenant_id: str, user_id: str, *, limit: int = 50, offset: int = 0
    ) -> list[Workspace]:
        self._not_implemented()
        return []

    async def add_workspace_membership(
        self, membership: WorkspaceMembership
    ) -> WorkspaceMembership:
        self._not_implemented()
        raise AssertionError("unreachable")

    async def get_workspace_membership(
        self, workspace_id: str, user_id: str
    ) -> WorkspaceMembership | None:
        self._not_implemented()
        return None

    async def list_workspace_members(self, workspace_id: str) -> list[WorkspaceMembership]:
        self._not_implemented()
        return []

    async def remove_workspace_membership(self, workspace_id: str, user_id: str) -> bool:
        self._not_implemented()
        return False

    async def record_audit_event(self, event: AuditEvent) -> AuditEvent:
        self._not_implemented()
        raise AssertionError("unreachable")

    async def list_audit_events(
        self,
        tenant_id: str,
        *,
        action: str | None = None,
        workspace_id: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[AuditEvent]:
        self._not_implemented()
        return []

    async def create_document_record(self, record: DocumentRecord) -> DocumentRecord:
        self._not_implemented()
        raise AssertionError("unreachable")

    async def get_document_record(self, document_id: str) -> DocumentRecord | None:
        self._not_implemented()
        return None

    async def list_document_records(
        self, workspace_id: str, *, limit: int = 50, offset: int = 0
    ) -> list[DocumentRecord]:
        self._not_implemented()
        return []

    async def update_document_record(self, record: DocumentRecord) -> DocumentRecord:
        self._not_implemented()
        raise AssertionError("unreachable")

    async def save_query_record(self, record: QueryRecord) -> QueryRecord:
        self._not_implemented()
        raise AssertionError("unreachable")

    async def get_query_record(self, query_id: str) -> QueryRecord | None:
        self._not_implemented()
        return None

    async def list_query_records(self, workspace_id: str, *, limit: int = 50) -> list[QueryRecord]:
        self._not_implemented()
        return []

    async def save_query_feedback(self, feedback: QueryFeedback) -> QueryFeedback:
        self._not_implemented()
        raise AssertionError("unreachable")

    async def get_workspace_analytics(
        self, tenant_id: str, workspace_id: str
    ) -> WorkspaceAnalytics:
        self._not_implemented()
        raise AssertionError("unreachable")

    async def add_document_version(self, version: DocumentVersion) -> DocumentVersion:
        self._not_implemented()
        raise AssertionError("unreachable")

    async def list_document_versions(self, document_id: str) -> list[DocumentVersion]:
        self._not_implemented()
        return []

    async def get_workspace_config(self, workspace_id: str) -> WorkspaceKnowledgeConfig | None:
        self._not_implemented()
        return None

    async def upsert_workspace_config(
        self, config: WorkspaceKnowledgeConfig
    ) -> WorkspaceKnowledgeConfig:
        self._not_implemented()
        raise AssertionError("unreachable")

    async def record_usage(self, record: UsageRecord) -> UsageRecord:
        self._not_implemented()
        raise AssertionError("unreachable")

    async def get_usage_summary(self, tenant_id: str) -> UsageSummary:
        self._not_implemented()
        raise AssertionError("unreachable")

    async def aclose(self) -> None:
        return None

    async def create_connector(self, connector: ExternalConnector) -> ExternalConnector:
        self._not_implemented()
        raise AssertionError("unreachable")

    async def get_connector(self, connector_id: str) -> ExternalConnector | None:
        self._not_implemented()
        return None

    async def list_connectors(self, workspace_id: str) -> list[ExternalConnector]:
        self._not_implemented()
        return []

    async def update_connector(self, connector: ExternalConnector) -> ExternalConnector:
        self._not_implemented()
        raise AssertionError("unreachable")

    async def delete_connector(self, connector_id: str) -> bool:
        self._not_implemented()
        return False
