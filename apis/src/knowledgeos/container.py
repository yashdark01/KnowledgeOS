"""Dependency Injection (DI) Composition Root for KnowledgeOS.

All provider/backend wiring happens here based strictly on typed `Settings`.
Business logic, probes, and future API/worker code depend only on `ports/*`.
Use `container.for_instance(...)` to override providers per tenant, workspace,
deployment instance, or unit test without monkeypatching.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from knowledgeos.adapters.auth.local_jwt import LocalJWTAuthProvider
from knowledgeos.adapters.embeddings.azure_openai import AzureOpenAIEmbeddings
from knowledgeos.adapters.embeddings.litellm_gateway import LiteLLMGatewayEmbeddings
from knowledgeos.adapters.embeddings.ollama import OllamaEmbeddings
from knowledgeos.adapters.embeddings.openai_emb import OpenAIEmbeddings
from knowledgeos.adapters.embeddings.stub import StubEmbeddings
from knowledgeos.adapters.events.aws_eventbridge import AWSEventBridgeBus
from knowledgeos.adapters.events.aws_sns import AWSSNSEventBus
from knowledgeos.adapters.events.log_bus import LogEventBus
from knowledgeos.adapters.events.redis_pubsub import RedisPubSubEventBus
from knowledgeos.adapters.llm.azure_openai import AzureOpenAILLM
from knowledgeos.adapters.llm.litellm_gateway import LiteLLMGatewayLLM
from knowledgeos.adapters.llm.ollama import OllamaLLM
from knowledgeos.adapters.llm.openai_llm import OpenAILLM
from knowledgeos.adapters.llm.stub import StubLLM
from knowledgeos.adapters.ocr.azure_docint import AzureDocIntelligenceOCR
from knowledgeos.adapters.ocr.local_oss import LocalOSSOCR
from knowledgeos.adapters.queue.aws_sqs import AWSSQSQueue
from knowledgeos.adapters.queue.in_memory import InMemoryQueue
from knowledgeos.adapters.queue.redis_streams import RedisStreamsQueue
from knowledgeos.adapters.rag.lightrag_store import LightRAGHTTPStore, StubLightRAGStore
from knowledgeos.adapters.repository.dynamodb_repo import DynamoDBMetadataRepo
from knowledgeos.adapters.repository.in_memory_repo import InMemoryMetadataRepo
from knowledgeos.adapters.repository.postgres_repo import PostgresMetadataRepo
from knowledgeos.adapters.storage.azure_blob import AzureBlobStorage
from knowledgeos.adapters.storage.in_memory import InMemoryObjectStorage
from knowledgeos.adapters.storage.s3_compat import S3CompatibleStorage
from knowledgeos.config import Settings
from knowledgeos.domain.errors import ConfigurationError
from knowledgeos.ports.auth import AuthProvider
from knowledgeos.ports.embeddings import EmbeddingProvider
from knowledgeos.ports.events import EventBus
from knowledgeos.ports.llm import LLMProvider
from knowledgeos.ports.ocr import OCRProvider
from knowledgeos.ports.queue import MessageQueue
from knowledgeos.ports.rag import RAGStore
from knowledgeos.ports.repository import MetadataRepository
from knowledgeos.ports.storage import ObjectStorage


def _resolve[T](name: str, registry: dict[str, Callable[[Settings], T]], settings: Settings) -> T:
    factory = registry.get(name)
    if factory is None:
        supported = ", ".join(sorted(registry))
        raise ConfigurationError(f"Unsupported provider '{name}'. Expected one of: {supported}")
    return factory(settings)


LLM_REGISTRY: dict[str, Callable[[Settings], LLMProvider]] = {
    "stub": lambda s: StubLLM(),
    "litellm": lambda s: LiteLLMGatewayLLM(
        base_url=s.litellm_base_url,
        api_key=s.litellm_api_key,
        model=s.litellm_chat_model,
        timeout=s.request_timeout_seconds,
    ),
    "openai": lambda s: OpenAILLM(
        api_key=s.openai_api_key,
        model=s.openai_chat_model,
        timeout=s.request_timeout_seconds,
    ),
    "azure_openai": lambda s: AzureOpenAILLM(
        endpoint=s.azure_openai_endpoint,
        api_key=s.azure_openai_api_key,
        api_version=s.azure_openai_api_version,
        deployment=s.azure_openai_chat_deployment,
    ),
    "ollama": lambda s: OllamaLLM(
        base_url=s.ollama_base_url,
        model=s.ollama_chat_model,
        timeout=s.request_timeout_seconds,
    ),
}

EMBEDDING_REGISTRY: dict[str, Callable[[Settings], EmbeddingProvider]] = {
    "stub": lambda s: StubEmbeddings(),
    "litellm": lambda s: LiteLLMGatewayEmbeddings(
        base_url=s.litellm_base_url,
        api_key=s.litellm_api_key,
        model=s.litellm_embed_model,
        timeout=s.request_timeout_seconds,
    ),
    "openai": lambda s: OpenAIEmbeddings(
        api_key=s.openai_api_key,
        model=s.openai_embed_model,
    ),
    "azure_openai": lambda s: AzureOpenAIEmbeddings(
        endpoint=s.azure_openai_endpoint,
        api_key=s.azure_openai_api_key,
        api_version=s.azure_openai_api_version,
        deployment=s.azure_openai_embed_deployment,
    ),
    "ollama": lambda s: OllamaEmbeddings(
        base_url=s.ollama_base_url,
        model=s.ollama_embed_model,
    ),
}

OCR_REGISTRY: dict[str, Callable[[Settings], OCRProvider]] = {
    "local_oss": lambda s: LocalOSSOCR(),
    "azure_docint": lambda s: AzureDocIntelligenceOCR(
        endpoint=s.azure_docint_endpoint,
        api_key=s.azure_docint_api_key,
    ),
}

STORAGE_REGISTRY: dict[str, Callable[[Settings], ObjectStorage]] = {
    "in_memory": lambda s: InMemoryObjectStorage(),
    "s3_compat": lambda s: S3CompatibleStorage(
        bucket=s.object_storage_bucket,
        region=s.aws_region if s.use_aws_s3 else s.object_storage_region,
        endpoint_url=s.effective_storage_endpoint,
        access_key=s.object_storage_access_key,
        secret_key=s.object_storage_secret_key,
    ),
    "azure_blob": lambda s: AzureBlobStorage(
        account_url=s.azure_blob_account_url,
        container=s.azure_blob_container,
    ),
}

AUTH_REGISTRY: dict[str, Callable[[Settings], AuthProvider]] = {
    "local_jwt": lambda s: LocalJWTAuthProvider(
        secret_key=s.jwt_secret_key,
        algorithm=s.jwt_algorithm,
        expire_minutes=s.jwt_expire_minutes,
    ),
}

REPOSITORY_REGISTRY: dict[str, Callable[[Settings], MetadataRepository]] = {
    "in_memory": lambda s: InMemoryMetadataRepo(),
    "postgres": lambda s: PostgresMetadataRepo(database_url=s.effective_database_url),
    "dynamodb": lambda s: DynamoDBMetadataRepo(
        table_name=s.aws_dynamodb_table_name,
        region=s.aws_region,
    ),
}

QUEUE_REGISTRY: dict[str, Callable[[Settings], MessageQueue]] = {
    "in_memory": lambda s: InMemoryQueue(),
    "redis_streams": lambda s: RedisStreamsQueue(redis_url=s.effective_redis_url),
    "aws_sqs": lambda s: AWSSQSQueue(
        queue_url=s.aws_sqs_queue_url,
        dlq_url=s.aws_sqs_dlq_url,
        region=s.aws_region,
    ),
}

EVENT_BUS_REGISTRY: dict[str, Callable[[Settings], EventBus]] = {
    "log": lambda s: LogEventBus(),
    "redis_pubsub": lambda s: RedisPubSubEventBus(redis_url=s.effective_redis_url),
    "aws_sns": lambda s: AWSSNSEventBus(
        topic_arn=s.aws_sns_topic_arn,
        region=s.aws_region,
    ),
    "aws_eventbridge": lambda s: AWSEventBridgeBus(
        bus_name=s.aws_eventbridge_bus_name,
        region=s.aws_region,
    ),
}

RAG_REGISTRY: dict[str, Callable[[Settings], RAGStore]] = {
    "stub": lambda s: StubLightRAGStore(),
    "http": lambda s: LightRAGHTTPStore(
        base_url=s.lightrag_base_url,
        api_key=s.lightrag_api_key,
        timeout=s.request_timeout_seconds,
    ),
}


@dataclass
class Container:
    """Lazy-initialized DI container exposing ports only."""

    settings: Settings
    _llm: LLMProvider | None = None
    _embeddings: EmbeddingProvider | None = None
    _ocr: OCRProvider | None = None
    _storage: ObjectStorage | None = None
    _repository: MetadataRepository | None = None
    _queue: MessageQueue | None = None
    _events: EventBus | None = None
    _rag: RAGStore | None = None
    _auth: AuthProvider | None = None

    def auth(self) -> AuthProvider:
        if self._auth is None:
            self._auth = _resolve(self.settings.auth_provider, AUTH_REGISTRY, self.settings)
        return self._auth

    def llm(self) -> LLMProvider:
        if self._llm is None:
            self._llm = _resolve(self.settings.llm_provider, LLM_REGISTRY, self.settings)
        return self._llm

    def embeddings(self) -> EmbeddingProvider:
        if self._embeddings is None:
            self._embeddings = _resolve(
                self.settings.embedding_provider, EMBEDDING_REGISTRY, self.settings
            )
        return self._embeddings

    def ocr(self) -> OCRProvider:
        if self._ocr is None:
            self._ocr = _resolve(self.settings.ocr_provider, OCR_REGISTRY, self.settings)
        return self._ocr

    def storage(self) -> ObjectStorage:
        if self._storage is None:
            self._storage = _resolve(
                self.settings.storage_provider, STORAGE_REGISTRY, self.settings
            )
        return self._storage

    def repository(self) -> MetadataRepository:
        if self._repository is None:
            self._repository = _resolve(
                self.settings.effective_repository_provider, REPOSITORY_REGISTRY, self.settings
            )
        return self._repository

    def queue(self) -> MessageQueue:
        if self._queue is None:
            self._queue = _resolve(
                self.settings.effective_queue_provider, QUEUE_REGISTRY, self.settings
            )
        return self._queue

    def events(self) -> EventBus:
        if self._events is None:
            self._events = _resolve(
                self.settings.effective_event_bus_provider, EVENT_BUS_REGISTRY, self.settings
            )
        return self._events

    def rag(self) -> RAGStore:
        if self._rag is None:
            self._rag = _resolve(self.settings.rag_mode, RAG_REGISTRY, self.settings)
        return self._rag

    def for_instance(self, **overrides: object) -> Container:
        """Create a scoped container for a specific tenant/workspace/test."""
        return Container(settings=self.settings.model_copy(update=overrides))

    async def aclose(self) -> None:
        """Gracefully close all initialized resources (SIGTERM-safe)."""
        for resource in (
            self._llm,
            self._embeddings,
            self._ocr,
            self._storage,
            self._repository,
            self._queue,
            self._events,
            self._rag,
        ):
            if resource is not None:
                await resource.aclose()


def build_container(settings: Settings | None = None) -> Container:
    return Container(settings=settings or Settings())
