"""FastAPI application factory for KnowledgeOS Control Plane (/api/v1)."""

from __future__ import annotations

from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from knowledgeos import __version__
from knowledgeos.api.routes import (
    analytics,
    audit,
    auth,
    documents,
    health,
    queries,
    tenants,
    workspaces,
)
from knowledgeos.config import Settings
from knowledgeos.container import Container, build_container
from knowledgeos.domain.errors import (
    AuthenticationError,
    AuthorizationError,
    ConflictError,
    KnowledgeOSError,
    NotFoundError,
)


def _error_response(status_code: int, code: str, message: str, request: Request) -> JSONResponse:
    request_id = str(getattr(request.state, "request_id", ""))
    return JSONResponse(
        status_code=status_code,
        content={"error": {"code": code, "message": message, "request_id": request_id}},
    )


def create_app(container: Container | None = None) -> FastAPI:
    app_container = container or build_container(Settings())

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        _app.state.container = app_container
        try:
            yield
        finally:
            await app_container.aclose()

    app = FastAPI(
        title="KnowledgeOS API",
        version=__version__,
        lifespan=lifespan,
    )
    app.state.container = app_container

    app.add_middleware(
        CORSMiddleware,
        allow_origins=app_container.settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def request_id_middleware(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        req_id = request.headers.get("X-Request-ID") or f"req_{uuid4().hex[:16]}"
        request.state.request_id = req_id
        response = await call_next(request)
        response.headers["X-Request-ID"] = req_id
        return response

    @app.exception_handler(AuthenticationError)
    async def _auth_error(request: Request, exc: AuthenticationError) -> JSONResponse:
        return _error_response(401, "AUTHENTICATION_FAILED", str(exc), request)

    @app.exception_handler(AuthorizationError)
    async def _authz_error(request: Request, exc: AuthorizationError) -> JSONResponse:
        return _error_response(403, "ACCESS_DENIED", str(exc), request)

    @app.exception_handler(NotFoundError)
    async def _not_found(request: Request, exc: NotFoundError) -> JSONResponse:
        return _error_response(404, "RESOURCE_NOT_FOUND", str(exc), request)

    @app.exception_handler(ConflictError)
    async def _conflict(request: Request, exc: ConflictError) -> JSONResponse:
        return _error_response(409, "RESOURCE_CONFLICT", str(exc), request)

    @app.exception_handler(KnowledgeOSError)
    async def _domain_error(request: Request, exc: KnowledgeOSError) -> JSONResponse:
        return _error_response(400, "BAD_REQUEST", str(exc), request)

    prefix = "/api/v1"
    app.include_router(health.router, prefix=prefix)
    app.include_router(auth.router, prefix=prefix)
    app.include_router(tenants.router, prefix=prefix)
    app.include_router(workspaces.router, prefix=prefix)
    app.include_router(documents.router, prefix=prefix)
    app.include_router(queries.router, prefix=prefix)
    app.include_router(analytics.router, prefix=prefix)
    app.include_router(audit.router, prefix=prefix)
    return app


app = create_app()
