"""FastAPI dependency injection helpers wired to `Container`."""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from knowledgeos.container import Container
from knowledgeos.domain.errors import AuthenticationError
from knowledgeos.domain.models import AuthContext
from knowledgeos.services.analytics_service import AnalyticsService
from knowledgeos.services.audit_service import AuditService
from knowledgeos.services.auth_service import AuthService
from knowledgeos.services.document_service import DocumentService
from knowledgeos.services.governance_service import GovernanceService
from knowledgeos.services.query_service import QueryService
from knowledgeos.services.tenant_service import TenantService
from knowledgeos.services.workspace_service import WorkspaceService

_bearer = HTTPBearer(auto_error=False)


def get_container(request: Request) -> Container:
    container: Container = request.app.state.container
    return container


def get_request_id(request: Request) -> str:
    return str(getattr(request.state, "request_id", ""))


def get_audit_service(c: Annotated[Container, Depends(get_container)]) -> AuditService:
    return AuditService(repo=c.repository(), events=c.events())


def get_auth_service(c: Annotated[Container, Depends(get_container)]) -> AuthService:
    return AuthService(repo=c.repository(), auth=c.auth())


def get_tenant_service(
    c: Annotated[Container, Depends(get_container)],
    audit: Annotated[AuditService, Depends(get_audit_service)],
) -> TenantService:
    return TenantService(repo=c.repository(), audit=audit)


def get_workspace_service(
    c: Annotated[Container, Depends(get_container)],
    audit: Annotated[AuditService, Depends(get_audit_service)],
) -> WorkspaceService:
    return WorkspaceService(repo=c.repository(), audit=audit)


def get_document_service(
    c: Annotated[Container, Depends(get_container)],
    audit: Annotated[AuditService, Depends(get_audit_service)],
) -> DocumentService:
    return DocumentService(
        repo=c.repository(),
        storage=c.storage(),
        queue=c.queue(),
        rag=c.rag(),
        audit=audit,
    )


def get_query_service(
    c: Annotated[Container, Depends(get_container)],
    audit: Annotated[AuditService, Depends(get_audit_service)],
) -> QueryService:
    return QueryService(repo=c.repository(), rag=c.rag(), audit=audit)


def get_analytics_service(
    c: Annotated[Container, Depends(get_container)],
) -> AnalyticsService:
    return AnalyticsService(repo=c.repository())


def get_governance_service(
    c: Annotated[Container, Depends(get_container)],
    audit: Annotated[AuditService, Depends(get_audit_service)],
) -> GovernanceService:
    return GovernanceService(repo=c.repository(), audit=audit)


async def get_current_context(
    request: Request,
    creds: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> AuthContext:
    if creds is None or creds.scheme.lower() != "bearer":
        raise AuthenticationError("Missing Bearer authentication token.")
    return await auth_service.resolve_context(creds.credentials, trace_id=get_request_id(request))
