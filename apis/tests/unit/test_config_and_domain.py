"""Unit tests for Settings resolvers and domain primitives."""

from __future__ import annotations

import pytest

from knowledgeos.config import Settings
from knowledgeos.domain.errors import (
    AuthenticationError,
    AuthorizationError,
    ConfigurationError,
    ConflictError,
    KnowledgeOSError,
    NamespaceValidationError,
    NotFoundError,
    ProviderNotConfiguredError,
)
from knowledgeos.domain.events import DomainEvent, MessageEnvelope
from knowledgeos.domain.models import TenantScope
from knowledgeos.domain.namespace import (
    build_cache_key,
    build_workspace_namespace,
    validate_opaque_id,
)


def test_settings_cors_and_local_resolvers() -> None:
    s = Settings(
        _env_file=None,  # type: ignore[call-arg]
        cors_origins=" http://localhost:3000 , https://app.example.com , ",
        database_url="postgresql://local/db",
        redis_url="redis://local:6379/0",
        object_storage_endpoint="http://127.0.0.1:9000",
        repository_provider="postgres",
        queue_provider="redis_streams",
        event_bus_provider="redis_pubsub",
    )
    assert s.cors_origin_list == ["http://localhost:3000", "https://app.example.com"]
    assert s.effective_database_url == "postgresql://local/db"
    assert s.effective_redis_url == "redis://local:6379/0"
    assert s.effective_storage_endpoint == "http://127.0.0.1:9000"
    assert s.effective_repository_provider == "postgres"
    assert s.effective_queue_provider == "redis_streams"
    assert s.effective_event_bus_provider == "redis_pubsub"


def test_settings_aws_flag_overrides() -> None:
    s = Settings(
        _env_file=None,  # type: ignore[call-arg]
        use_aws_rds=True,
        aws_rds_host="rds.example.com",
        aws_rds_user="admin",
        aws_rds_password="secret",
        aws_rds_db="kos",
        use_aws_elasticache=True,
        aws_elasticache_redis_url="rediss://ec.example.com:6379/0",
        use_aws_s3=True,
        object_storage_endpoint="http://127.0.0.1:9000",
        use_aws_dynamodb=True,
        use_aws_sqs=True,
        use_aws_sns=True,
    )
    assert "rds.example.com:5432/kos?sslmode=require" in s.effective_database_url
    assert s.effective_redis_url == "rediss://ec.example.com:6379/0"
    assert s.effective_storage_endpoint == ""
    assert s.effective_repository_provider == "dynamodb"
    assert s.effective_queue_provider == "aws_sqs"
    assert s.effective_event_bus_provider == "aws_sns"

    s_direct = Settings(
        _env_file=None,  # type: ignore[call-arg]
        use_aws_rds=True,
        aws_rds_database_url="postgresql://direct/kos",
        use_aws_eventbridge=True,
    )
    assert s_direct.effective_database_url == "postgresql://direct/kos"
    assert s_direct.effective_event_bus_provider == "aws_eventbridge"

    s_empty_rds = Settings(_env_file=None, use_aws_rds=True)  # type: ignore[call-arg]
    assert s_empty_rds.effective_database_url == ""


def test_settings_sns_and_eventbridge_conflict() -> None:
    s = Settings(
        _env_file=None,  # type: ignore[call-arg]
        use_aws_sns=True,
        use_aws_eventbridge=True,
    )
    with pytest.raises(ConfigurationError, match="not both"):
        _ = s.effective_event_bus_provider


def test_domain_error_hierarchy() -> None:
    for err_cls in (
        AuthenticationError,
        AuthorizationError,
        ConfigurationError,
        ConflictError,
        NamespaceValidationError,
        NotFoundError,
        ProviderNotConfiguredError,
    ):
        assert issubclass(err_cls, KnowledgeOSError)


def test_namespace_and_cache_key_validation() -> None:
    assert validate_opaque_id("ten_alpha", kind="tenant_id") == "ten_alpha"
    assert build_workspace_namespace("ten_a", "ws_b") == "ten_a__ws_b"
    assert build_cache_key("ten_a", "ws_b", "abc123") == "kos:ten_a__ws_b:query:abc123"

    for bad in ("", "BadCase", "a__b", "has-dash", "has space"):
        with pytest.raises(NamespaceValidationError):
            validate_opaque_id(bad, kind="tenant_id")

    with pytest.raises(NamespaceValidationError, match="exceeds"):
        build_workspace_namespace("a" * 35, "b" * 35)

    for bad_hash in ("", "a:b", "a b"):
        with pytest.raises(NamespaceValidationError):
            build_cache_key("ten_a", "ws_b", bad_hash)


def test_models_and_events_round_trip() -> None:
    scope = TenantScope(tenant_id="ten_a", workspace_id="ws_b", trace_id="tr_1")
    assert scope.namespace == "ten_a__ws_b"

    env = MessageEnvelope(
        job_id="job_1",
        job_type="document.ingest",
        tenant_id="ten_a",
        workspace_id="ws_b",
        document_id="doc_1",
        object_key="ten_a/ws_b/doc_1/file.txt",
        idempotency_key="idem_1",
        trace_id="tr_1",
    )
    rehydrated = MessageEnvelope.model_validate_json(env.model_dump_json())
    assert rehydrated == env

    evt = DomainEvent(
        event_type="document.indexed",
        tenant_id="ten_a",
        workspace_id="ws_b",
        trace_id="tr_1",
        data={"document_id": "doc_1"},
    )
    assert DomainEvent.model_validate_json(evt.model_dump_json()).data["document_id"] == "doc_1"
