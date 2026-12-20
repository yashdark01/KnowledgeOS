# Phase 0 Storage Matrix

| Layer | Active Local / Cloud Choice | AWS Production Swap Flag | Status |
|---|---|---|---|
| Relational DB | **Supabase PostgreSQL 17.12** (`DATABASE_URL`) | `USE_AWS_RDS=true` (**AWS RDS PG**) / `USE_AWS_DYNAMODB=true` | **Verified** |
| Vector Store | **Qdrant Cloud cluster** (`QDRANT_URL` + `QDRANT_API_KEY`) | — (managed Qdrant Cloud) | **Verified** |
| Graph Store | **Neo4j 5 Community** (`kos-neo4j`) | Neo4j on EC2 / Aura | **Healthy** |
| Object Storage | **MinIO** (`kos-minio`, `pgsty/minio:latest`) | `USE_AWS_S3=true` (**AWS S3** via IAM) | **Healthy** |
| Cache / Queue / PubSub | **Redis 7** (`kos-redis`) | `USE_AWS_ELASTICACHE=true`, `USE_AWS_SQS=true`, `USE_AWS_SNS=true`, `USE_AWS_EVENTBRIDGE=true` | **Healthy** |
| LLM Gateway | **LiteLLM** (`kos-litellm` — Groq → Gemini → Mistral → OpenRouter → Ollama) | Deploy container on EC2 from ECR | **Healthy** |
| LightRAG KV/DocStatus | `JsonKVStorage` / `JsonDocStatusStorage` (local volume) | `PGKVStorage` / `PGDocStatusStorage` (IPv4 RDS/pooler) | **Healthy** |
