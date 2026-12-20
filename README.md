# KnowledgeOS

One centralized AI knowledge platform. Multiple workspaces. Isolated knowledge. Intelligent retrieval. Built to scale.

## Current Status

- **Phase 0 — Technical Validation:** Complete (`docker-compose.yml`, DI + Ports & Adapters, `USE_AWS_*` flags, LiteLLM gateway, LightRAG container, Supabase PG + Qdrant Cloud verified, ADR-001–010).
- **Phase 1 — Platform Foundation:** Complete (FastAPI `/api/v1`, JWT + `bcrypt` auth, RBAC, audit logs, Alembic `0001`).
- **Phase 2 & 3 — Documents, Assistant & Shadcn UI:** Complete (all REST endpoints, Alembic `0002`, real `boto3` S3/MinIO storage, **Next.js 15.5.14 + 100% Shadcn UI + Redux Toolkit + Axios**, strict `HttpOnly` cookie auth middleware & DAL).
- **Phase 4 & Gap Closures — Governance, Worker & Hardening:** Complete (Alembic `0003`, document versions, workspace knowledge/retention config, usage/cost summary, standalone `knowledgeos.workers.ingestion` over Redis Streams + DLQ, Redis Pub/Sub events, pre-signed PUT URLs, `ocr_enabled` enforcement, pagination, sliding-window rate limiting with stale-bucket pruning).
- **Top-3 Feature Completion:** Complete (**TEN-08** authorized cross-workspace search, **DOC-09** bulk multi-file upload, **DOC-10** external storage connectors + Alembic `0004` applied on Supabase, **Azure AI Document Intelligence** async REST OCR adapter).
- **Automated Testing:** Complete — **58/58 backend offline tests (83% coverage)**, **2/2 live Redis/LightRAG tests**, **7/7 frontend Jest + React Testing Library suites (32/32 tests, ~80% coverage)**, strict `mypy` (88 source files), `ruff`, `tsc --noEmit`.

## Repository Layout

| Folder | Purpose |
|---|---|
| `apis/` | Backend (Python 3.12, `uv`, FastAPI `/api/v1`, SQLAlchemy 2.0 + Alembic, Ports & Adapters + DI, tests, ADRs) |
| `web/` | Frontend (Next.js 15.5.14, App Router, TypeScript, Tailwind CSS, **100% Shadcn UI**, **Redux Toolkit** + Axios) |
| `infra/` | Shared container configs (`litellm/config.yaml`, `postgres/init/01_extensions.sql` reference) |
| `docs/` | Product-level documentation (`KnowledgeOS_PRD.md` & architecture diagram) |
| `.github/` | GitHub Actions CI/CD (`.github/workflows/ci.yml`: `ruff`, `mypy --strict`, `pytest`, Compose check, Docker build) |

## Environment Files (No Root `.env`)

Never commit populated `.env` files. Only two scoped env files exist:

| File | Purpose |
|---|---|
| `apis/.env.example` → `apis/.env` | Backend config, `USE_AWS_*` flags, Compose vars (`--env-file apis/.env`), Supabase/RDS, Qdrant Cloud, **LiteLLM** keys |
| `web/.env.example` → `web/.env.local` | Frontend public `NEXT_PUBLIC_*` vars only (never backend secrets) |

## Local-to-AWS Switching Flags (`apis/.env`)

Flip any flag to `true` to switch from local/dev services to AWS managed equivalents with zero code changes:
- `USE_AWS_RDS` (Supabase PG ↔ **AWS RDS PostgreSQL**)
- `USE_AWS_ELASTICACHE` (local Redis ↔ **AWS ElastiCache Redis**)
- `USE_AWS_S3` (MinIO ↔ **AWS S3** via IAM role)
- `USE_AWS_SQS` (local queue ↔ **AWS SQS** + DLQ)
- `USE_AWS_SNS` / `USE_AWS_EVENTBRIDGE` (Redis Pub/Sub ↔ **AWS SNS / EventBridge**)
- `USE_AWS_DYNAMODB` (PostgreSQL repo ↔ **AWS DynamoDB**)

## Docker Services (`knowledgeos-net`)

| Container | Profile | Purpose / AWS Equivalent |
|---|---|---|
| `kos-lightrag` (`v1.5.8/0355`) | *(default)* | Dedicated LightRAG server (`QdrantVectorDBStorage` + `Neo4JStorage`) |
| `kos-litellm` | *(default)* | Multi-provider LLM Gateway (fallback, retries, rate limits, Redis cache) |
| `kos-neo4j` (`neo4j:5-community`) | *(default)* | LightRAG knowledge graph |
| `kos-redis` (`redis:7-alpine`) | *(default)* | Redis Streams queue, Pub/Sub events, LiteLLM cache (**ElastiCache**) |
| `kos-minio` (`pgsty/minio:latest`) | *(default)* | Local S3-compatible object storage (**AWS S3**) |
| `kos-ollama` | `oss-local` | Optional local open-source LLM & embeddings |

*(Managed external services — no local container: **Supabase PostgreSQL 17.12** via `DATABASE_URL` and **Qdrant Cloud cluster** via `QDRANT_URL` + `QDRANT_API_KEY`.)*

## Multi-Provider LLM Gateway (LiteLLM)

All providers sit behind [infra/litellm/config.yaml](infra/litellm/config.yaml):
- **Free-Tier / OSS Chat (`kos-chat-free`):** Groq → Gemini → Mistral → OpenRouter (free) → Ollama (local)
- **Enterprise Chat (`kos-chat-openai`):** OpenAI → Azure OpenAI → Anthropic → AWS Bedrock → `kos-chat-free`
- **Embeddings:** Gemini (`kos-embed-free`, **768d default**) → Ollama (`kos-embed-local`), plus `kos-embed-mistral` (1024d separate alias), OpenAI, Bedrock Titan, and Cohere

## Run Locally (Step-by-Step)

```bash
# 1. Install backend dependencies (Python 3.12 + uv)
make setup

# 2. Verify live cloud connections (Supabase PG, Qdrant Cloud, 4 LLM API keys)
cd apis && .venv/bin/python scripts/phase0/check_connections.py
.venv/bin/python scripts/phase0/check_llm_keys.py && cd ..

# 3. Start all 5 core containers on knowledgeos-net
make up

# 4. Run Alembic database migrations (0001 -> 0004)
make migrate

# 5. Start the FastAPI backend server (http://127.0.0.1:8000/docs)
make api

# 6. Start the async ingestion worker (Redis Streams) in a second terminal
make worker

# 7. Start the Next.js web app in a third terminal (http://127.0.0.1:3000)
make web

# 8. Run all automated checks (backend pytest + coverage, live smoke, frontend Jest, lint)
make test
make test-live
make test-web
make lint

# Stop all containers when done
make down
```

### Local Service URLs
- **Next.js Web App:** http://127.0.0.1:3000
- **FastAPI Swagger Docs:** http://127.0.0.1:8000/docs
- **FastAPI Readiness:** http://127.0.0.1:8000/api/v1/health/ready
- **LightRAG WebUI & API docs:** http://127.0.0.1:9621/webui and http://127.0.0.1:9621/docs
- **LiteLLM Gateway health:** http://127.0.0.1:4000/health/liveliness
- **MinIO Console:** http://127.0.0.1:9001
- **Neo4j Browser:** http://127.0.0.1:7474
- **Redis:** `127.0.0.1:6379`

See [apis/docs/phase0/runbook.md](apis/docs/phase0/runbook.md) and [apis/docs/adr/README.md](apis/docs/adr/README.md) for backend operations and architecture decisions.
