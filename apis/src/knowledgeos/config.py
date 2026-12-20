"""Typed 12-factor configuration for KnowledgeOS backend.

Supports explicit `USE_AWS_*` flags to flip cleanly between local Docker
containers and AWS managed services (RDS, ElastiCache, S3, SQS, SNS,
EventBridge, DynamoDB) with zero changes to domain or orchestration code.
"""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict

from knowledgeos.domain.errors import ConfigurationError


class Settings(BaseSettings):
    """Environment-driven settings controlling provider & backend wiring."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_env: str = "development"
    log_level: str = "INFO"
    request_timeout_seconds: float = 30.0

    # API server & Auth (Phase 1)
    api_host: str = "127.0.0.1"
    api_port: int = 8000
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    rate_limit_enabled: bool = True
    auth_provider: str = "local_jwt"
    jwt_secret_key: str = "dev-only-change-me-in-production-32chars"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60

    # --- Local Container vs AWS Managed Service Flags ---
    use_aws_rds: bool = False
    use_aws_elasticache: bool = False
    use_aws_s3: bool = False
    use_aws_sqs: bool = False
    use_aws_sns: bool = False
    use_aws_eventbridge: bool = False
    use_aws_dynamodb: bool = False

    # Active provider selections (used when corresponding USE_AWS_* flag is False)
    llm_provider: str = "stub"
    embedding_provider: str = "stub"
    ocr_provider: str = "local_oss"
    storage_provider: str = "s3_compat"
    repository_provider: str = "postgres"
    queue_provider: str = "in_memory"
    event_bus_provider: str = "log"
    rag_mode: str = "stub"  # stub | http

    # Managed Supabase PostgreSQL (no local Postgres container)
    supabase_url: str = ""
    supabase_api_key: str = ""
    database_url: str = ""
    redis_url: str = ""
    neo4j_uri: str = ""

    # AWS managed endpoints (used when corresponding USE_AWS_* flag is True)
    aws_rds_host: str = ""
    aws_rds_port: int = 5432
    aws_rds_db: str = "knowledgeos"
    aws_rds_user: str = ""
    aws_rds_password: str = ""
    aws_rds_sslmode: str = "require"
    aws_rds_database_url: str = ""
    aws_elasticache_redis_url: str = ""

    # Object storage (MinIO locally / AWS S3 in production)
    object_storage_endpoint: str = ""
    object_storage_bucket: str = "knowledgeos-private"
    object_storage_region: str = "us-east-1"
    object_storage_access_key: str = ""
    object_storage_secret_key: str = ""

    # LightRAG server container
    lightrag_base_url: str = "http://127.0.0.1:9621"
    lightrag_api_key: str = ""

    # Managed Qdrant cluster (no local Qdrant container)
    qdrant_url: str = ""
    qdrant_api_key: str = ""

    # LiteLLM gateway middleware
    litellm_base_url: str = "http://127.0.0.1:4000"
    litellm_api_key: str = ""
    litellm_chat_model: str = "kos-chat-free"
    litellm_embed_model: str = "kos-embed-free"

    # Direct providers
    openai_api_key: str = ""
    openai_chat_model: str = "gpt-4o-mini"
    openai_embed_model: str = "text-embedding-3-small"

    azure_openai_endpoint: str = ""
    azure_openai_api_key: str = ""
    azure_openai_api_version: str = "2024-08-01-preview"
    azure_openai_chat_deployment: str = ""
    azure_openai_embed_deployment: str = ""

    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_chat_model: str = "llama3.1:8b"
    ollama_embed_model: str = "nomic-embed-text"

    # Azure AI Document Intelligence & Blob Storage
    azure_docint_endpoint: str = ""
    azure_docint_api_key: str = ""
    azure_blob_account_url: str = ""
    azure_blob_container: str = "knowledgeos-private"

    # AWS messaging & DynamoDB (use IAM role on EC2/ECS — no static keys)
    aws_region: str = "us-east-1"
    aws_sqs_queue_url: str = ""
    aws_sqs_dlq_url: str = ""
    aws_sns_topic_arn: str = ""
    aws_eventbridge_bus_name: str = ""
    aws_dynamodb_table_name: str = ""

    # --- Effective Resolvers (read by DI Container) ---
    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def effective_database_url(self) -> str:
        if not self.use_aws_rds:
            return self.database_url
        if self.aws_rds_database_url:
            return self.aws_rds_database_url
        if self.aws_rds_host and self.aws_rds_user:
            return (
                f"postgresql://{self.aws_rds_user}:{self.aws_rds_password}"
                f"@{self.aws_rds_host}:{self.aws_rds_port}/{self.aws_rds_db}"
                f"?sslmode={self.aws_rds_sslmode}"
            )
        return ""

    @property
    def effective_redis_url(self) -> str:
        return self.aws_elasticache_redis_url if self.use_aws_elasticache else self.redis_url

    @property
    def effective_storage_endpoint(self) -> str:
        # AWS S3 uses native regional endpoint + EC2/ECS IAM role when use_aws_s3=True
        return "" if self.use_aws_s3 else self.object_storage_endpoint

    @property
    def effective_repository_provider(self) -> str:
        return "dynamodb" if self.use_aws_dynamodb else self.repository_provider

    @property
    def effective_queue_provider(self) -> str:
        return "aws_sqs" if self.use_aws_sqs else self.queue_provider

    @property
    def effective_event_bus_provider(self) -> str:
        if self.use_aws_sns and self.use_aws_eventbridge:
            raise ConfigurationError(
                "Enable only one of USE_AWS_SNS or USE_AWS_EVENTBRIDGE, not both."
            )
        if self.use_aws_eventbridge:
            return "aws_eventbridge"
        if self.use_aws_sns:
            return "aws_sns"
        return self.event_bus_provider
