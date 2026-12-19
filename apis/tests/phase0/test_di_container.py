"""Tests proving Dependency Injection & config-driven provider swaps."""

from __future__ import annotations

import pytest

from knowledgeos.adapters.events.aws_eventbridge import AWSEventBridgeBus
from knowledgeos.adapters.events.aws_sns import AWSSNSEventBus
from knowledgeos.adapters.events.redis_pubsub import RedisPubSubEventBus
from knowledgeos.adapters.llm.azure_openai import AzureOpenAILLM
from knowledgeos.adapters.llm.litellm_gateway import LiteLLMGatewayLLM
from knowledgeos.adapters.llm.stub import StubLLM
from knowledgeos.adapters.ocr.azure_docint import AzureDocIntelligenceOCR
from knowledgeos.adapters.ocr.local_oss import LocalOSSOCR
from knowledgeos.adapters.queue.aws_sqs import AWSSQSQueue
from knowledgeos.adapters.queue.redis_streams import RedisStreamsQueue
from knowledgeos.adapters.repository.dynamodb_repo import DynamoDBMetadataRepo
from knowledgeos.adapters.repository.postgres_repo import PostgresMetadataRepo
from knowledgeos.config import Settings
from knowledgeos.container import Container, build_container
from knowledgeos.domain.errors import ConfigurationError, ProviderNotConfiguredError
from knowledgeos.domain.models import TenantScope


async def test_stub_llm_and_per_instance_override(container: Container) -> None:
    assert isinstance(container.llm(), StubLLM)
    scope = TenantScope(tenant_id="ten_alpha", workspace_id="wsp_hr")
    reply = await container.llm().generate("hello leave policy", scope=scope)
    assert "ten_alpha__wsp_hr" in reply

    scoped = container.for_instance(
        llm_provider="litellm",
        litellm_base_url="http://127.0.0.1:4000",
    )
    assert isinstance(scoped.llm(), LiteLLMGatewayLLM)
    await scoped.aclose()


async def test_azure_and_aws_adapters_swap_via_config() -> None:
    settings = Settings(
        llm_provider="azure_openai",
        azure_openai_endpoint="https://example.openai.azure.com",
        azure_openai_api_key="test-key",
        azure_openai_chat_deployment="gpt-4o-mini",
        ocr_provider="azure_docint",
        azure_docint_endpoint="https://example.cognitiveservices.azure.com",
        azure_docint_api_key="test-key",
        repository_provider="dynamodb",
        aws_dynamodb_table_name="kos-meta",
        queue_provider="aws_sqs",
        aws_sqs_queue_url="https://sqs.us-east-1.amazonaws.com/123/kos",
        event_bus_provider="aws_eventbridge",
        aws_eventbridge_bus_name="kos-events",
    )
    c = build_container(settings)
    assert isinstance(c.llm(), AzureOpenAILLM)
    assert isinstance(c.ocr(), AzureDocIntelligenceOCR)
    assert isinstance(c.repository(), DynamoDBMetadataRepo)
    assert isinstance(c.queue(), AWSSQSQueue)
    assert isinstance(c.events(), AWSEventBridgeBus)

    sns_c = c.for_instance(
        event_bus_provider="aws_sns",
        aws_sns_topic_arn="arn:aws:sns:us-east-1:123:kos",
    )
    assert isinstance(sns_c.events(), AWSSNSEventBus)

    local_c = c.for_instance(
        use_aws_rds=False,
        ocr_provider="local_oss",
        repository_provider="postgres",
        database_url="postgresql://local/kos",
        queue_provider="redis_streams",
        redis_url="redis://127.0.0.1:6379/0",
        event_bus_provider="redis_pubsub",
    )
    assert isinstance(local_c.ocr(), LocalOSSOCR)
    assert isinstance(local_c.repository(), PostgresMetadataRepo)
    assert isinstance(local_c.queue(), RedisStreamsQueue)
    assert isinstance(local_c.events(), RedisPubSubEventBus)


def test_unknown_provider_fails_loudly(container: Container) -> None:
    bad = container.for_instance(llm_provider="nonexistent")
    with pytest.raises(ConfigurationError):
        bad.llm()


def test_missing_cloud_credentials_fail_loudly() -> None:
    c = build_container(Settings(ocr_provider="azure_docint"))
    with pytest.raises(ProviderNotConfiguredError):
        c.ocr()


def test_use_aws_flags_switch_local_containers_to_aws_services() -> None:
    settings = Settings(
        use_aws_rds=False,
        use_aws_elasticache=False,
        use_aws_s3=False,
        use_aws_sqs=False,
        use_aws_sns=False,
        use_aws_eventbridge=False,
        use_aws_dynamodb=False,
        # Local defaults
        database_url="postgresql://local/kos",
        redis_url="redis://127.0.0.1:6379/0",
        object_storage_endpoint="http://127.0.0.1:9000",
        object_storage_bucket="knowledgeos-private",
        # AWS targets
        aws_rds_database_url="postgresql://rds.example.amazonaws.com/kos",
        aws_elasticache_redis_url="rediss://elasticache.example.amazonaws.com:6379/0",
        aws_sqs_queue_url="https://sqs.us-east-1.amazonaws.com/123/kos",
        aws_sns_topic_arn="arn:aws:sns:us-east-1:123:kos",
        aws_eventbridge_bus_name="kos-events",
        aws_dynamodb_table_name="kos-meta",
    )
    assert settings.effective_database_url == "postgresql://local/kos"
    assert settings.effective_redis_url == "redis://127.0.0.1:6379/0"
    assert settings.effective_storage_endpoint == "http://127.0.0.1:9000"

    aws_settings = settings.model_copy(
        update={
            "use_aws_rds": True,
            "use_aws_elasticache": True,
            "use_aws_s3": True,
            "use_aws_sqs": True,
            "use_aws_eventbridge": True,
            "use_aws_dynamodb": True,
        }
    )
    assert aws_settings.effective_database_url == "postgresql://rds.example.amazonaws.com/kos"
    assert aws_settings.effective_redis_url == "rediss://elasticache.example.amazonaws.com:6379/0"
    assert aws_settings.effective_storage_endpoint == ""

    c = build_container(aws_settings)
    assert isinstance(c.repository(), DynamoDBMetadataRepo)
    assert isinstance(c.queue(), AWSSQSQueue)
    assert isinstance(c.events(), AWSEventBridgeBus)

    sns_only = aws_settings.model_copy(update={"use_aws_eventbridge": False, "use_aws_sns": True})
    assert isinstance(build_container(sns_only).events(), AWSSNSEventBus)

    with pytest.raises(ConfigurationError):
        _ = aws_settings.model_copy(update={"use_aws_sns": True}).effective_event_bus_provider
