"""Shared fixtures for Phase 2+3 REST API tests (in-memory DB, storage, queue, RAG)."""

from __future__ import annotations

from collections.abc import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient

from knowledgeos.api.main import create_app
from knowledgeos.config import Settings
from knowledgeos.container import build_container


@pytest.fixture
async def client() -> AsyncIterator[AsyncClient]:
    settings = Settings(
        llm_provider="stub",
        embedding_provider="stub",
        storage_provider="in_memory",
        repository_provider="in_memory",
        queue_provider="in_memory",
        event_bus_provider="log",
        rag_mode="stub",
        use_aws_rds=False,
        use_aws_s3=False,
        use_aws_dynamodb=False,
        use_aws_sqs=False,
        use_aws_sns=False,
        use_aws_eventbridge=False,
        jwt_secret_key="test-secret-key-at-least-32-bytes-long",
    )
    app = create_app(build_container(settings))
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
