"""Shared pytest fixtures for Phase 0 tests."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from pathlib import Path

import pytest

from knowledgeos.config import Settings
from knowledgeos.container import Container, build_container

FIXTURES_DIR = Path(__file__).resolve().parents[1] / "fixtures" / "phase0"


@pytest.fixture
def manifest() -> list[dict[str, str]]:
    data = json.loads((FIXTURES_DIR / "manifest.json").read_text(encoding="utf-8"))
    docs: list[dict[str, str]] = data["documents"]
    return docs


@pytest.fixture
def fixture_text() -> dict[str, str]:
    data = json.loads((FIXTURES_DIR / "manifest.json").read_text(encoding="utf-8"))
    return {
        doc["document_id"]: (FIXTURES_DIR / doc["file"]).read_text(encoding="utf-8")
        for doc in data["documents"]
    }


@pytest.fixture
async def container() -> AsyncIterator[Container]:
    settings = Settings(
        llm_provider="stub",
        embedding_provider="stub",
        ocr_provider="local_oss",
        storage_provider="s3_compat",
        repository_provider="postgres",
        queue_provider="in_memory",
        event_bus_provider="log",
        rag_mode="stub",
        database_url="postgresql://local/test",
        redis_url="redis://127.0.0.1:6379/0",
        object_storage_bucket="knowledgeos-test",
    )
    c = build_container(settings)
    yield c
    await c.aclose()
