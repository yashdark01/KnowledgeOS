# KnowledgeOS

One centralized AI knowledge platform. Multiple workspaces. Isolated knowledge. Intelligent retrieval. Built to scale.

## Repository Layout

| Folder | Purpose |
|---|---|
| `apis/` | Backend (Python 3.12, `uv`, Ports & Adapters + DI, LightRAG & LiteLLM adapters, Phase 0 probes & tests, backend ADRs) |
| `web/` | Frontend (Next.js — placeholder for Phase 1) |
| `infra/` | Shared container configs (`postgres` init extensions, `litellm` multi-provider gateway config) |
| `docs/` | Product-level documentation (`KnowledgeOS_PRD.md` & architecture diagram) |
| `.github/` | GitHub Actions CI/CD workflows (lint, mypy, pytest, Compose validation, Docker build; AWS ECR ready) |

## Environment Files (Strictly Separated)

Never commit populated `.env` files. There is **no root `.env`**—only two scoped env files:

| File | Purpose |
|---|---|
| `apis/.env.example` → `apis/.env` | Backend config, Docker Compose container vars (`--env-file apis/.env`), & **LiteLLM** provider keys |
| `web/.env.example` → `web/.env.local` | Frontend public `NEXT_PUBLIC_*` vars only (never backend secrets) |

## Docker Services (`knowledgeos-net`)

| Container | Profile | Purpose / AWS Equivalent |
|---|---|---|
| `neo4j` (`neo4j:5-community`) | *(default)* | LightRAG knowledge graph |
| `redis` (`redis:7-alpine`) | *(default)* | Redis Streams queue, Pub/Sub events, LiteLLM cache (**AWS ElastiCache**) |
| `minio` (`pgsty/minio:latest`) | *(default)* | Local S3-compatible object storage (**AWS S3**) |
| `lightrag` | *(default)* | Dedicated LightRAG server container |
| `litellm` | `gateway` | LiteLLM Proxy middleware (routing, fallbacks, retries, rate limits, caching) |
| `ollama` | `oss-local` | Optional local open-source LLM & embeddings |

*(Managed external services — no local container: **Supabase PostgreSQL** via `SUPABASE_URL`/`SUPABASE_API_KEY`/`DATABASE_URL` and **Qdrant Cloud cluster** via `QDRANT_URL`/`QDRANT_API_KEY` in `apis/.env`.)*

## Multi-Provider LLM Gateway (LiteLLM)

All providers sit behind [infra/litellm/config.yaml](infra/litellm/config.yaml). Set `LLM_PROVIDER=litellm` and `EMBEDDING_PROVIDER=litellm` in `apis/.env` to route 100% of requests through LiteLLM:

- **Free-Tier / OSS Chat (`kos-chat-free`):** Groq → Gemini → OpenRouter (free tier) → Ollama (local)
- **Additional Chat Providers:** Mistral, DeepSeek, Together AI, Cohere
- **Enterprise Chat (`kos-chat-openai`):** OpenAI → Azure OpenAI → Anthropic → AWS Bedrock → `kos-chat-free`
- **Embeddings:** Gemini (`kos-embed-free`) → Ollama (`kos-embed-local`), plus OpenAI → AWS Bedrock Titan → Cohere → Gemini

## Run Locally (Step-by-Step)

```bash
# 1. Install backend dependencies (Python 3.12 + uv)
make setup

# 2. Verify live cloud connections (Supabase PostgreSQL, Qdrant Cloud, LLM keys)
cd apis && .venv/bin/python scripts/phase0/check_connections.py
.venv/bin/python scripts/phase0/check_llm_keys.py && cd ..

# 3. Start all 5 core containers on knowledgeos-net
#    (kos-neo4j, kos-redis, kos-minio, kos-lightrag, kos-litellm)
make up

# 4. Run database migrations on Supabase PostgreSQL (or AWS RDS when USE_AWS_RDS=true)
make migrate

# 5. Start the FastAPI backend server (http://127.0.0.1:8000/docs)
make api

# 6. Start the Next.js web app in a second terminal (http://127.0.0.1:3000)
make web

# 7. Run all automated checks (Phase 0 + Phase 1 tests, ruff, mypy --strict)
make test
make lint

# Stop all containers when done
make down
```

### Local Service URLs
- **Next.js Web App:** http://127.0.0.1:3000
- **FastAPI Docs (Swagger):** http://127.0.0.1:8000/docs
- **FastAPI Health:** http://127.0.0.1:8000/api/v1/health/ready
- **LightRAG WebUI & API docs:** http://127.0.0.1:9621/webui and http://127.0.0.1:9621/docs
- **LiteLLM Gateway health:** http://127.0.0.1:4000/health/liveliness
- **MinIO Console:** http://127.0.0.1:9001
- **Neo4j Browser:** http://127.0.0.1:7474
- **Redis:** `127.0.0.1:6379`

See [apis/docs/phase0/runbook.md](apis/docs/phase0/runbook.md) for detailed instructions and AWS ECR/EC2 notes.
