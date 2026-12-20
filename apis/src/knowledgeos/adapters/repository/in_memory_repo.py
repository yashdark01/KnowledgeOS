"""Deterministic in-memory MetadataRepository for fast zero-DB CI & unit tests."""

from __future__ import annotations

from knowledgeos.domain.errors import ConflictError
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


class InMemoryMetadataRepo:
    def __init__(self) -> None:
        self._users: dict[str, UserWithSecret] = {}
        self._users_by_email: dict[str, str] = {}
        self._tenants: dict[str, Tenant] = {}
        self._tenant_members: dict[tuple[str, str], TenantMembership] = {}
        self._workspaces: dict[str, Workspace] = {}
        self._workspace_members: dict[tuple[str, str], WorkspaceMembership] = {}
        self._audit_events: list[AuditEvent] = []
        self._doc_records: dict[str, DocumentRecord] = {}
        self._queries: dict[str, QueryRecord] = {}
        self._feedback: list[QueryFeedback] = []
        self._doc_versions: list[DocumentVersion] = []
        self._ws_configs: dict[str, WorkspaceKnowledgeConfig] = {}
        self._usage: list[UsageRecord] = []
        self._connectors: dict[str, ExternalConnector] = {}

    async def create_user(self, user: UserWithSecret) -> User:
        key = user.email.lower()
        if key in self._users_by_email:
            raise ConflictError("An account with this email already exists.")
        self._users[user.user_id] = user
        self._users_by_email[key] = user.user_id
        return User(**user.model_dump(exclude={"password_hash"}))

    async def get_user_by_email(self, email: str) -> UserWithSecret | None:
        uid = self._users_by_email.get(email.lower())
        return self._users.get(uid) if uid else None

    async def get_user_by_id(self, user_id: str) -> User | None:
        u = self._users.get(user_id)
        return User(**u.model_dump(exclude={"password_hash"})) if u else None

    async def create_tenant(self, tenant: Tenant) -> Tenant:
        if any(t.slug == tenant.slug for t in self._tenants.values()):
            raise ConflictError(f"Tenant slug '{tenant.slug}' already exists.")
        self._tenants[tenant.tenant_id] = tenant
        return tenant

    async def get_tenant(self, tenant_id: str) -> Tenant | None:
        return self._tenants.get(tenant_id)

    async def list_tenants_for_user(
        self, user_id: str, *, limit: int = 50, offset: int = 0
    ) -> list[Tenant]:
        tids = {m.tenant_id for m in self._tenant_members.values() if m.user_id == user_id}
        items = [self._tenants[t] for t in tids if t in self._tenants]
        return items[offset : offset + limit]

    async def add_tenant_membership(self, membership: TenantMembership) -> TenantMembership:
        self._tenant_members[(membership.tenant_id, membership.user_id)] = membership
        return membership

    async def get_tenant_membership(self, tenant_id: str, user_id: str) -> TenantMembership | None:
        return self._tenant_members.get((tenant_id, user_id))

    async def create_workspace(self, workspace: Workspace) -> Workspace:
        if any(
            w.tenant_id == workspace.tenant_id and w.slug == workspace.slug
            for w in self._workspaces.values()
        ):
            raise ConflictError(f"Workspace slug '{workspace.slug}' already exists in tenant.")
        self._workspaces[workspace.workspace_id] = workspace
        return workspace

    async def get_workspace(self, workspace_id: str) -> Workspace | None:
        return self._workspaces.get(workspace_id)

    async def update_workspace(self, workspace: Workspace) -> Workspace:
        self._workspaces[workspace.workspace_id] = workspace
        return workspace

    async def list_workspaces_for_user(
        self, tenant_id: str, user_id: str, *, limit: int = 50, offset: int = 0
    ) -> list[Workspace]:
        tm = self._tenant_members.get((tenant_id, user_id))
        if tm and tm.role in {"platform_admin", "tenant_admin"}:
            items = [w for w in self._workspaces.values() if w.tenant_id == tenant_id]
            return items[offset : offset + limit]
        wids = {
            m.workspace_id
            for m in self._workspace_members.values()
            if m.tenant_id == tenant_id and m.user_id == user_id
        }
        items = [self._workspaces[w] for w in wids if w in self._workspaces]
        return items[offset : offset + limit]

    async def add_workspace_membership(
        self, membership: WorkspaceMembership
    ) -> WorkspaceMembership:
        self._workspace_members[(membership.workspace_id, membership.user_id)] = membership
        return membership

    async def get_workspace_membership(
        self, workspace_id: str, user_id: str
    ) -> WorkspaceMembership | None:
        return self._workspace_members.get((workspace_id, user_id))

    async def list_workspace_members(self, workspace_id: str) -> list[WorkspaceMembership]:
        return [m for m in self._workspace_members.values() if m.workspace_id == workspace_id]

    async def remove_workspace_membership(self, workspace_id: str, user_id: str) -> bool:
        return self._workspace_members.pop((workspace_id, user_id), None) is not None

    async def record_audit_event(self, event: AuditEvent) -> AuditEvent:
        self._audit_events.append(event)
        return event

    async def list_audit_events(
        self,
        tenant_id: str,
        *,
        action: str | None = None,
        workspace_id: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[AuditEvent]:
        events = [e for e in self._audit_events if e.tenant_id == tenant_id]
        if action:
            events = [e for e in events if e.action == action]
        if workspace_id:
            events = [e for e in events if e.workspace_id == workspace_id]
        ordered = list(reversed(events))
        return ordered[offset : offset + limit]

    async def create_document_record(self, record: DocumentRecord) -> DocumentRecord:
        self._doc_records[record.document_id] = record
        return record

    async def get_document_record(self, document_id: str) -> DocumentRecord | None:
        return self._doc_records.get(document_id)

    async def list_document_records(
        self, workspace_id: str, *, limit: int = 50, offset: int = 0
    ) -> list[DocumentRecord]:
        docs = [
            d
            for d in self._doc_records.values()
            if d.workspace_id == workspace_id and d.status != "deleted"
        ]
        return sorted(docs, key=lambda d: d.created_at, reverse=True)[offset : offset + limit]

    async def update_document_record(self, record: DocumentRecord) -> DocumentRecord:
        self._doc_records[record.document_id] = record
        return record

    async def save_query_record(self, record: QueryRecord) -> QueryRecord:
        self._queries[record.query_id] = record
        return record

    async def get_query_record(self, query_id: str) -> QueryRecord | None:
        return self._queries.get(query_id)

    async def list_query_records(self, workspace_id: str, *, limit: int = 50) -> list[QueryRecord]:
        items = [q for q in self._queries.values() if q.workspace_id == workspace_id]
        return sorted(items, key=lambda q: q.created_at, reverse=True)[:limit]

    async def save_query_feedback(self, feedback: QueryFeedback) -> QueryFeedback:
        self._feedback.append(feedback)
        return feedback

    async def get_workspace_analytics(
        self, tenant_id: str, workspace_id: str
    ) -> WorkspaceAnalytics:
        docs = [
            d
            for d in self._doc_records.values()
            if d.tenant_id == tenant_id and d.workspace_id == workspace_id and d.status != "deleted"
        ]
        by_status: dict[str, int] = {}
        for d in docs:
            by_status[d.status] = by_status.get(d.status, 0) + 1
        queries = [
            q
            for q in self._queries.values()
            if q.tenant_id == tenant_id and q.workspace_id == workspace_id
        ]
        fbs = [
            f for f in self._feedback if f.tenant_id == tenant_id and f.workspace_id == workspace_id
        ]
        return WorkspaceAnalytics(
            workspace_id=workspace_id,
            tenant_id=tenant_id,
            total_documents=len(docs),
            documents_by_status=by_status,
            total_queries=len(queries),
            insufficient_evidence_queries=sum(1 for q in queries if q.insufficient_evidence),
            feedback_up=sum(1 for f in fbs if f.rating == "up"),
            feedback_down=sum(1 for f in fbs if f.rating == "down"),
        )

    async def add_document_version(self, version: DocumentVersion) -> DocumentVersion:
        self._doc_versions.append(version)
        return version

    async def list_document_versions(self, document_id: str) -> list[DocumentVersion]:
        items = [v for v in self._doc_versions if v.document_id == document_id]
        return sorted(items, key=lambda v: v.version_number, reverse=True)

    async def get_workspace_config(self, workspace_id: str) -> WorkspaceKnowledgeConfig | None:
        return self._ws_configs.get(workspace_id)

    async def upsert_workspace_config(
        self, config: WorkspaceKnowledgeConfig
    ) -> WorkspaceKnowledgeConfig:
        self._ws_configs[config.workspace_id] = config
        return config

    async def record_usage(self, record: UsageRecord) -> UsageRecord:
        self._usage.append(record)
        return record

    async def get_usage_summary(self, tenant_id: str) -> UsageSummary:
        rows = [u for u in self._usage if u.tenant_id == tenant_id]
        by_op: dict[str, int] = {}
        for u in rows:
            by_op[u.operation] = by_op.get(u.operation, 0) + 1
        avg_lat = (sum(u.latency_ms for u in rows) / len(rows)) if rows else 0.0
        return UsageSummary(
            tenant_id=tenant_id,
            total_operations=len(rows),
            total_prompt_tokens=sum(u.prompt_tokens for u in rows),
            total_completion_tokens=sum(u.completion_tokens for u in rows),
            total_estimated_cost_usd=round(sum(u.estimated_cost_usd for u in rows), 6),
            by_operation=by_op,
            avg_latency_ms=round(avg_lat, 1),
        )

    async def aclose(self) -> None:
        return None

    async def create_connector(self, connector: ExternalConnector) -> ExternalConnector:
        self._connectors[connector.connector_id] = connector
        return connector

    async def get_connector(self, connector_id: str) -> ExternalConnector | None:
        return self._connectors.get(connector_id)

    async def list_connectors(self, workspace_id: str) -> list[ExternalConnector]:
        items = [c for c in self._connectors.values() if c.workspace_id == workspace_id]
        return sorted(items, key=lambda c: c.created_at, reverse=True)

    async def update_connector(self, connector: ExternalConnector) -> ExternalConnector:
        self._connectors[connector.connector_id] = connector
        return connector

    async def delete_connector(self, connector_id: str) -> bool:
        return self._connectors.pop(connector_id, None) is not None
