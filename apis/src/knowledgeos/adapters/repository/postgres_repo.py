"""Async PostgreSQL MetadataRepository (works on Supabase PG & AWS RDS PostgreSQL)."""

from __future__ import annotations

from typing import cast
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from knowledgeos.adapters.repository.db_models import (
    AuditEventORM,
    DocumentORM,
    DocumentVersionORM,
    ExternalConnectorORM,
    QueryFeedbackORM,
    QueryRecordORM,
    TenantMembershipORM,
    TenantORM,
    UsageRecordORM,
    UserORM,
    WorkspaceKnowledgeConfigORM,
    WorkspaceMembershipORM,
    WorkspaceORM,
)
from knowledgeos.domain.errors import ConflictError, ProviderNotConfiguredError
from knowledgeos.domain.models import (
    AuditEvent,
    Citation,
    DocumentRecord,
    DocumentStatus,
    DocumentVersion,
    ExternalConnector,
    FeedbackRating,
    QueryFeedback,
    QueryRecord,
    RetrievalMode,
    Tenant,
    TenantMembership,
    TenantRole,
    UsageRecord,
    UsageSummary,
    User,
    UserWithSecret,
    Workspace,
    WorkspaceAnalytics,
    WorkspaceKnowledgeConfig,
    WorkspaceMembership,
    WorkspaceRole,
)


def to_asyncpg_url_and_args(raw_url: str) -> tuple[str, dict[str, object]]:
    """Normalize standard postgresql:// URLs (with ?sslmode=require) for SQLAlchemy+asyncpg."""
    parsed = urlparse(raw_url)
    scheme = parsed.scheme
    if scheme in {"postgres", "postgresql"}:
        scheme = "postgresql+asyncpg"
    query_pairs = dict(parse_qsl(parsed.query, keep_blank_values=True))
    sslmode = query_pairs.pop("sslmode", "")
    new_url = urlunparse(parsed._replace(scheme=scheme, query=urlencode(query_pairs)))
    connect_args: dict[str, object] = {}
    if sslmode and sslmode != "disable":
        connect_args["ssl"] = "require"
    return new_url, connect_args


class PostgresMetadataRepo:
    def __init__(self, *, database_url: str) -> None:
        if not database_url:
            raise ProviderNotConfiguredError("DATABASE_URL is required for postgres repository.")
        url, connect_args = to_asyncpg_url_and_args(database_url)
        self._engine: AsyncEngine = create_async_engine(
            url,
            pool_pre_ping=False,
            pool_size=10,
            max_overflow=10,
            pool_recycle=300,
            connect_args=connect_args,
        )
        self._sessions: async_sessionmaker[AsyncSession] = async_sessionmaker(
            self._engine, expire_on_commit=False
        )

    async def create_user(self, user: UserWithSecret) -> User:
        orm = UserORM(
            id=user.user_id,
            email=user.email.lower(),
            password_hash=user.password_hash,
            full_name=user.full_name,
            status=user.status,
            created_at=user.created_at,
        )
        async with self._sessions() as session:
            session.add(orm)
            try:
                await session.commit()
            except IntegrityError as exc:
                await session.rollback()
                raise ConflictError("An account with this email already exists.") from exc
        return User(
            user_id=orm.id,
            email=orm.email,
            full_name=orm.full_name,
            status=orm.status,
            created_at=orm.created_at,
        )

    async def get_user_by_email(self, email: str) -> UserWithSecret | None:
        async with self._sessions() as session:
            row = await session.scalar(select(UserORM).where(UserORM.email == email.lower()))
        if row is None:
            return None
        return UserWithSecret(
            user_id=row.id,
            email=row.email,
            password_hash=row.password_hash,
            full_name=row.full_name,
            status=row.status,
            created_at=row.created_at,
        )

    async def get_user_by_id(self, user_id: str) -> User | None:
        async with self._sessions() as session:
            row = await session.get(UserORM, user_id)
        if row is None:
            return None
        return User(
            user_id=row.id,
            email=row.email,
            full_name=row.full_name,
            status=row.status,
            created_at=row.created_at,
        )

    async def create_tenant(self, tenant: Tenant) -> Tenant:
        orm = TenantORM(
            id=tenant.tenant_id,
            name=tenant.name,
            slug=tenant.slug,
            status=tenant.status,
            created_at=tenant.created_at,
        )
        async with self._sessions() as session:
            session.add(orm)
            try:
                await session.commit()
            except IntegrityError as exc:
                await session.rollback()
                raise ConflictError(f"Tenant slug '{tenant.slug}' already exists.") from exc
        return tenant

    async def get_tenant(self, tenant_id: str) -> Tenant | None:
        async with self._sessions() as session:
            row = await session.get(TenantORM, tenant_id)
        if row is None:
            return None
        return Tenant(
            tenant_id=row.id,
            name=row.name,
            slug=row.slug,
            status=row.status,
            created_at=row.created_at,
        )

    async def list_tenants_for_user(
        self, user_id: str, *, limit: int = 50, offset: int = 0
    ) -> list[Tenant]:
        stmt = (
            select(TenantORM)
            .join(TenantMembershipORM, TenantMembershipORM.tenant_id == TenantORM.id)
            .where(TenantMembershipORM.user_id == user_id)
            .order_by(TenantORM.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        async with self._sessions() as session:
            rows = (await session.scalars(stmt)).all()
        return [
            Tenant(
                tenant_id=r.id, name=r.name, slug=r.slug, status=r.status, created_at=r.created_at
            )
            for r in rows
        ]

    async def add_tenant_membership(self, membership: TenantMembership) -> TenantMembership:
        async with self._sessions() as session:
            existing = await session.scalar(
                select(TenantMembershipORM).where(
                    TenantMembershipORM.tenant_id == membership.tenant_id,
                    TenantMembershipORM.user_id == membership.user_id,
                )
            )
            if existing is not None:
                existing.role = membership.role
            else:
                session.add(
                    TenantMembershipORM(
                        tenant_id=membership.tenant_id,
                        user_id=membership.user_id,
                        role=membership.role,
                        created_at=membership.created_at,
                    )
                )
            await session.commit()
        return membership

    async def get_tenant_membership(self, tenant_id: str, user_id: str) -> TenantMembership | None:
        stmt = select(TenantMembershipORM).where(
            TenantMembershipORM.tenant_id == tenant_id,
            TenantMembershipORM.user_id == user_id,
        )
        async with self._sessions() as session:
            row = await session.scalar(stmt)
        if row is None:
            return None
        return TenantMembership(
            tenant_id=row.tenant_id,
            user_id=row.user_id,
            role=cast(TenantRole, row.role),
            created_at=row.created_at,
        )

    async def create_workspace(self, workspace: Workspace) -> Workspace:
        orm = WorkspaceORM(
            id=workspace.workspace_id,
            tenant_id=workspace.tenant_id,
            name=workspace.name,
            slug=workspace.slug,
            description=workspace.description,
            category=workspace.category,
            status=workspace.status,
            created_at=workspace.created_at,
        )
        async with self._sessions() as session:
            session.add(orm)
            try:
                await session.commit()
            except IntegrityError as exc:
                await session.rollback()
                raise ConflictError(
                    f"Workspace slug '{workspace.slug}' already exists in tenant."
                ) from exc
        return workspace

    async def get_workspace(self, workspace_id: str) -> Workspace | None:
        async with self._sessions() as session:
            row = await session.get(WorkspaceORM, workspace_id)
        if row is None:
            return None
        return Workspace(
            workspace_id=row.id,
            tenant_id=row.tenant_id,
            name=row.name,
            slug=row.slug,
            description=row.description,
            category=row.category,
            status=row.status,
            created_at=row.created_at,
        )

    async def update_workspace(self, workspace: Workspace) -> Workspace:
        async with self._sessions() as session:
            row = await session.get(WorkspaceORM, workspace.workspace_id)
            if row is not None:
                row.name = workspace.name
                row.description = workspace.description
                row.category = workspace.category
                row.status = workspace.status
                await session.commit()
        return workspace

    async def list_workspaces_for_user(
        self, tenant_id: str, user_id: str, *, limit: int = 50, offset: int = 0
    ) -> list[Workspace]:
        tm = await self.get_tenant_membership(tenant_id, user_id)
        if tm and tm.role in {"platform_admin", "tenant_admin"}:
            stmt = (
                select(WorkspaceORM)
                .where(WorkspaceORM.tenant_id == tenant_id)
                .order_by(WorkspaceORM.created_at.desc())
                .offset(offset)
                .limit(limit)
            )
        else:
            stmt = (
                select(WorkspaceORM)
                .join(
                    WorkspaceMembershipORM, WorkspaceMembershipORM.workspace_id == WorkspaceORM.id
                )
                .where(
                    WorkspaceORM.tenant_id == tenant_id,
                    WorkspaceMembershipORM.user_id == user_id,
                )
                .order_by(WorkspaceORM.created_at.desc())
                .offset(offset)
                .limit(limit)
            )
        async with self._sessions() as session:
            rows = (await session.scalars(stmt)).all()
        return [
            Workspace(
                workspace_id=r.id,
                tenant_id=r.tenant_id,
                name=r.name,
                slug=r.slug,
                description=r.description,
                category=r.category,
                status=r.status,
                created_at=r.created_at,
            )
            for r in rows
        ]

    async def add_workspace_membership(
        self, membership: WorkspaceMembership
    ) -> WorkspaceMembership:
        async with self._sessions() as session:
            existing = await session.scalar(
                select(WorkspaceMembershipORM).where(
                    WorkspaceMembershipORM.workspace_id == membership.workspace_id,
                    WorkspaceMembershipORM.user_id == membership.user_id,
                )
            )
            if existing is not None:
                existing.role = membership.role
            else:
                session.add(
                    WorkspaceMembershipORM(
                        tenant_id=membership.tenant_id,
                        workspace_id=membership.workspace_id,
                        user_id=membership.user_id,
                        role=membership.role,
                        created_at=membership.created_at,
                    )
                )
            await session.commit()
        return membership

    async def get_workspace_membership(
        self, workspace_id: str, user_id: str
    ) -> WorkspaceMembership | None:
        stmt = select(WorkspaceMembershipORM).where(
            WorkspaceMembershipORM.workspace_id == workspace_id,
            WorkspaceMembershipORM.user_id == user_id,
        )
        async with self._sessions() as session:
            row = await session.scalar(stmt)
        if row is None:
            return None
        return WorkspaceMembership(
            tenant_id=row.tenant_id,
            workspace_id=row.workspace_id,
            user_id=row.user_id,
            role=cast(WorkspaceRole, row.role),
            created_at=row.created_at,
        )

    async def list_workspace_members(self, workspace_id: str) -> list[WorkspaceMembership]:
        stmt = select(WorkspaceMembershipORM).where(
            WorkspaceMembershipORM.workspace_id == workspace_id
        )
        async with self._sessions() as session:
            rows = (await session.scalars(stmt)).all()
        return [
            WorkspaceMembership(
                tenant_id=r.tenant_id,
                workspace_id=r.workspace_id,
                user_id=r.user_id,
                role=cast(WorkspaceRole, r.role),
                created_at=r.created_at,
            )
            for r in rows
        ]

    async def remove_workspace_membership(self, workspace_id: str, user_id: str) -> bool:
        stmt = delete(WorkspaceMembershipORM).where(
            WorkspaceMembershipORM.workspace_id == workspace_id,
            WorkspaceMembershipORM.user_id == user_id,
        )
        async with self._sessions() as session:
            result = await session.execute(stmt)
            await session.commit()
            return bool(result.rowcount)  # type: ignore[attr-defined]

    async def record_audit_event(self, event: AuditEvent) -> AuditEvent:
        orm = AuditEventORM(
            id=event.event_id,
            tenant_id=event.tenant_id,
            workspace_id=event.workspace_id,
            actor_user_id=event.actor_user_id,
            action=event.action,
            resource_type=event.resource_type,
            resource_id=event.resource_id,
            trace_id=event.trace_id,
            metadata_json=event.metadata,
            created_at=event.created_at,
        )
        async with self._sessions() as session:
            session.add(orm)
            await session.commit()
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
        stmt = select(AuditEventORM).where(AuditEventORM.tenant_id == tenant_id)
        if action:
            stmt = stmt.where(AuditEventORM.action == action)
        if workspace_id:
            stmt = stmt.where(AuditEventORM.workspace_id == workspace_id)
        stmt = stmt.order_by(AuditEventORM.created_at.desc()).offset(offset).limit(limit)
        async with self._sessions() as session:
            rows = (await session.scalars(stmt)).all()
        return [
            AuditEvent(
                event_id=r.id,
                tenant_id=r.tenant_id,
                workspace_id=r.workspace_id,
                actor_user_id=r.actor_user_id,
                action=r.action,
                resource_type=r.resource_type,
                resource_id=r.resource_id,
                trace_id=r.trace_id,
                metadata=r.metadata_json,
                created_at=r.created_at,
            )
            for r in rows
        ]

    @staticmethod
    def _doc_from_orm(r: DocumentORM) -> DocumentRecord:
        return DocumentRecord(
            document_id=r.id,
            tenant_id=r.tenant_id,
            workspace_id=r.workspace_id,
            filename=r.filename,
            mime_type=r.mime_type,
            size_bytes=r.size_bytes,
            checksum_sha256=r.checksum_sha256,
            object_key=r.object_key,
            status=cast(DocumentStatus, r.status),
            error_message=r.error_message,
            version=r.version,
            created_at=r.created_at,
            updated_at=r.updated_at,
        )

    async def create_document_record(self, record: DocumentRecord) -> DocumentRecord:
        orm = DocumentORM(
            id=record.document_id,
            tenant_id=record.tenant_id,
            workspace_id=record.workspace_id,
            filename=record.filename,
            mime_type=record.mime_type,
            size_bytes=record.size_bytes,
            checksum_sha256=record.checksum_sha256,
            object_key=record.object_key,
            status=record.status,
            error_message=record.error_message,
            version=record.version,
            created_at=record.created_at,
            updated_at=record.updated_at,
        )
        async with self._sessions() as session:
            session.add(orm)
            await session.commit()
        return record

    async def get_document_record(self, document_id: str) -> DocumentRecord | None:
        async with self._sessions() as session:
            row = await session.get(DocumentORM, document_id)
        return self._doc_from_orm(row) if row else None

    async def list_document_records(
        self, workspace_id: str, *, limit: int = 50, offset: int = 0
    ) -> list[DocumentRecord]:
        stmt = (
            select(DocumentORM)
            .where(DocumentORM.workspace_id == workspace_id, DocumentORM.status != "deleted")
            .order_by(DocumentORM.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        async with self._sessions() as session:
            rows = (await session.scalars(stmt)).all()
        return [self._doc_from_orm(r) for r in rows]

    async def update_document_record(self, record: DocumentRecord) -> DocumentRecord:
        async with self._sessions() as session:
            row = await session.get(DocumentORM, record.document_id)
            if row is not None:
                row.status = record.status
                row.error_message = record.error_message
                row.version = record.version
                row.updated_at = record.updated_at
                await session.commit()
        return record

    @staticmethod
    def _query_from_orm(r: QueryRecordORM) -> QueryRecord:
        return QueryRecord(
            query_id=r.id,
            tenant_id=r.tenant_id,
            workspace_id=r.workspace_id,
            user_id=r.user_id,
            question=r.question,
            mode=cast(RetrievalMode, r.mode),
            answer=r.answer,
            citations=[Citation.model_validate(c) for c in r.citations_json],
            evidence_count=r.evidence_count,
            insufficient_evidence=r.insufficient_evidence,
            trace_id=r.trace_id,
            created_at=r.created_at,
        )

    async def save_query_record(self, record: QueryRecord) -> QueryRecord:
        orm = QueryRecordORM(
            id=record.query_id,
            tenant_id=record.tenant_id,
            workspace_id=record.workspace_id,
            user_id=record.user_id,
            question=record.question,
            mode=record.mode,
            answer=record.answer,
            citations_json=[c.model_dump() for c in record.citations],
            evidence_count=record.evidence_count,
            insufficient_evidence=record.insufficient_evidence,
            trace_id=record.trace_id,
            created_at=record.created_at,
        )
        async with self._sessions() as session:
            session.add(orm)
            await session.commit()
        return record

    async def get_query_record(self, query_id: str) -> QueryRecord | None:
        async with self._sessions() as session:
            row = await session.get(QueryRecordORM, query_id)
        return self._query_from_orm(row) if row else None

    async def list_query_records(self, workspace_id: str, *, limit: int = 50) -> list[QueryRecord]:
        stmt = (
            select(QueryRecordORM)
            .where(QueryRecordORM.workspace_id == workspace_id)
            .order_by(QueryRecordORM.created_at.desc())
            .limit(limit)
        )
        async with self._sessions() as session:
            rows = (await session.scalars(stmt)).all()
        return [self._query_from_orm(r) for r in rows]

    async def save_query_feedback(self, feedback: QueryFeedback) -> QueryFeedback:
        orm = QueryFeedbackORM(
            id=feedback.feedback_id,
            query_id=feedback.query_id,
            tenant_id=feedback.tenant_id,
            workspace_id=feedback.workspace_id,
            user_id=feedback.user_id,
            rating=feedback.rating,
            comment=feedback.comment,
            created_at=feedback.created_at,
        )
        async with self._sessions() as session:
            session.add(orm)
            await session.commit()
        return feedback

    async def get_workspace_analytics(
        self, tenant_id: str, workspace_id: str
    ) -> WorkspaceAnalytics:
        async with self._sessions() as session:
            docs = (
                await session.scalars(
                    select(DocumentORM).where(
                        DocumentORM.tenant_id == tenant_id,
                        DocumentORM.workspace_id == workspace_id,
                        DocumentORM.status != "deleted",
                    )
                )
            ).all()
            queries = (
                await session.scalars(
                    select(QueryRecordORM).where(
                        QueryRecordORM.tenant_id == tenant_id,
                        QueryRecordORM.workspace_id == workspace_id,
                    )
                )
            ).all()
            feedbacks = (
                await session.scalars(
                    select(QueryFeedbackORM).where(
                        QueryFeedbackORM.tenant_id == tenant_id,
                        QueryFeedbackORM.workspace_id == workspace_id,
                    )
                )
            ).all()
        by_status: dict[str, int] = {}
        for d in docs:
            by_status[d.status] = by_status.get(d.status, 0) + 1
        return WorkspaceAnalytics(
            workspace_id=workspace_id,
            tenant_id=tenant_id,
            total_documents=len(docs),
            documents_by_status=by_status,
            total_queries=len(queries),
            insufficient_evidence_queries=sum(1 for q in queries if q.insufficient_evidence),
            feedback_up=sum(1 for f in feedbacks if cast(FeedbackRating, f.rating) == "up"),
            feedback_down=sum(1 for f in feedbacks if cast(FeedbackRating, f.rating) == "down"),
        )

    async def add_document_version(self, version: DocumentVersion) -> DocumentVersion:
        orm = DocumentVersionORM(
            id=version.version_id,
            document_id=version.document_id,
            tenant_id=version.tenant_id,
            workspace_id=version.workspace_id,
            version_number=version.version_number,
            object_key=version.object_key,
            checksum_sha256=version.checksum_sha256,
            size_bytes=version.size_bytes,
            status=version.status,
            created_at=version.created_at,
        )
        async with self._sessions() as session:
            session.add(orm)
            await session.commit()
        return version

    async def list_document_versions(self, document_id: str) -> list[DocumentVersion]:
        stmt = (
            select(DocumentVersionORM)
            .where(DocumentVersionORM.document_id == document_id)
            .order_by(DocumentVersionORM.version_number.desc())
        )
        async with self._sessions() as session:
            rows = (await session.scalars(stmt)).all()
        return [
            DocumentVersion(
                version_id=r.id,
                document_id=r.document_id,
                tenant_id=r.tenant_id,
                workspace_id=r.workspace_id,
                version_number=r.version_number,
                object_key=r.object_key,
                checksum_sha256=r.checksum_sha256,
                size_bytes=r.size_bytes,
                status=cast(DocumentStatus, r.status),
                created_at=r.created_at,
            )
            for r in rows
        ]

    async def get_workspace_config(self, workspace_id: str) -> WorkspaceKnowledgeConfig | None:
        async with self._sessions() as session:
            row = await session.get(WorkspaceKnowledgeConfigORM, workspace_id)
        if row is None:
            return None
        return WorkspaceKnowledgeConfig(
            workspace_id=row.workspace_id,
            tenant_id=row.tenant_id,
            default_retrieval_mode=cast(RetrievalMode, row.default_retrieval_mode),
            llm_model_alias=row.llm_model_alias,
            embedding_model_alias=row.embedding_model_alias,
            ocr_enabled=row.ocr_enabled,
            retention_days=row.retention_days,
            updated_at=row.updated_at,
        )

    async def upsert_workspace_config(
        self, config: WorkspaceKnowledgeConfig
    ) -> WorkspaceKnowledgeConfig:
        async with self._sessions() as session:
            existing = await session.get(WorkspaceKnowledgeConfigORM, config.workspace_id)
            if existing is None:
                session.add(
                    WorkspaceKnowledgeConfigORM(
                        workspace_id=config.workspace_id,
                        tenant_id=config.tenant_id,
                        default_retrieval_mode=config.default_retrieval_mode,
                        llm_model_alias=config.llm_model_alias,
                        embedding_model_alias=config.embedding_model_alias,
                        ocr_enabled=config.ocr_enabled,
                        retention_days=config.retention_days,
                        updated_at=config.updated_at,
                    )
                )
            else:
                existing.default_retrieval_mode = config.default_retrieval_mode
                existing.llm_model_alias = config.llm_model_alias
                existing.embedding_model_alias = config.embedding_model_alias
                existing.ocr_enabled = config.ocr_enabled
                existing.retention_days = config.retention_days
                existing.updated_at = config.updated_at
            await session.commit()
        return config

    async def record_usage(self, record: UsageRecord) -> UsageRecord:
        orm = UsageRecordORM(
            id=record.usage_id,
            tenant_id=record.tenant_id,
            workspace_id=record.workspace_id,
            user_id=record.user_id,
            operation=record.operation,
            provider=record.provider,
            model=record.model,
            prompt_tokens=record.prompt_tokens,
            completion_tokens=record.completion_tokens,
            latency_ms=record.latency_ms,
            estimated_cost_usd=record.estimated_cost_usd,
            trace_id=record.trace_id,
            created_at=record.created_at,
        )
        async with self._sessions() as session:
            session.add(orm)
            await session.commit()
        return record

    async def get_usage_summary(self, tenant_id: str) -> UsageSummary:
        stmt = select(UsageRecordORM).where(UsageRecordORM.tenant_id == tenant_id)
        async with self._sessions() as session:
            rows = (await session.scalars(stmt)).all()
        by_op: dict[str, int] = {}
        for r in rows:
            by_op[r.operation] = by_op.get(r.operation, 0) + 1
        avg_lat = (sum(r.latency_ms for r in rows) / len(rows)) if rows else 0.0
        return UsageSummary(
            tenant_id=tenant_id,
            total_operations=len(rows),
            total_prompt_tokens=sum(r.prompt_tokens for r in rows),
            total_completion_tokens=sum(r.completion_tokens for r in rows),
            total_estimated_cost_usd=round(sum(r.estimated_cost_usd for r in rows), 6),
            by_operation=by_op,
            avg_latency_ms=round(avg_lat, 1),
        )

    async def aclose(self) -> None:
        await self._engine.dispose()

    @staticmethod
    def _to_connector(row: ExternalConnectorORM) -> ExternalConnector:
        return ExternalConnector(
            connector_id=row.id,
            tenant_id=row.tenant_id,
            workspace_id=row.workspace_id,
            name=row.name,
            connector_type=row.connector_type,  # type: ignore[arg-type]
            config=dict(row.config_json or {}),
            status=row.status,  # type: ignore[arg-type]
            last_synced_at=row.last_synced_at,
            last_error=row.last_error,
            created_by=row.created_by,
            created_at=row.created_at,
            updated_at=row.updated_at,
        )

    async def create_connector(self, connector: ExternalConnector) -> ExternalConnector:
        orm = ExternalConnectorORM(
            id=connector.connector_id,
            tenant_id=connector.tenant_id,
            workspace_id=connector.workspace_id,
            name=connector.name,
            connector_type=connector.connector_type,
            config_json=connector.config,
            status=connector.status,
            last_synced_at=connector.last_synced_at,
            last_error=connector.last_error,
            created_by=connector.created_by,
            created_at=connector.created_at,
            updated_at=connector.updated_at,
        )
        async with self._sessions() as session:
            session.add(orm)
            await session.commit()
        return connector

    async def get_connector(self, connector_id: str) -> ExternalConnector | None:
        async with self._sessions() as session:
            row = await session.get(ExternalConnectorORM, connector_id)
            return self._to_connector(row) if row is not None else None

    async def list_connectors(self, workspace_id: str) -> list[ExternalConnector]:
        stmt = (
            select(ExternalConnectorORM)
            .where(ExternalConnectorORM.workspace_id == workspace_id)
            .order_by(ExternalConnectorORM.created_at.desc())
        )
        async with self._sessions() as session:
            rows = (await session.scalars(stmt)).all()
            return [self._to_connector(r) for r in rows]

    async def update_connector(self, connector: ExternalConnector) -> ExternalConnector:
        async with self._sessions() as session:
            row = await session.get(ExternalConnectorORM, connector.connector_id)
            if row is not None:
                row.status = connector.status
                row.last_synced_at = connector.last_synced_at
                row.last_error = connector.last_error
                row.updated_at = connector.updated_at
                await session.commit()
        return connector

    async def delete_connector(self, connector_id: str) -> bool:
        stmt = delete(ExternalConnectorORM).where(ExternalConnectorORM.id == connector_id)
        async with self._sessions() as session:
            res = await session.execute(stmt)
            await session.commit()
            return bool(res.rowcount)  # type: ignore[attr-defined]
