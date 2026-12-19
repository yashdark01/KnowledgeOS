# Phase 0 Runbook — Local Docker & Probe Execution

## Prerequisites
- `uv` (Python 3.12 managed automatically)
- Docker & Docker Compose

## 1. Environment Setup (No root `.env` — only `apis/` & `web/`)
```bash
cp apis/.env.example apis/.env # Backend, Docker Compose vars & LiteLLM provider keys
# Later in Phase 1:
cp web/.env.example web/.env.local
```

## 2. Install & Verify Backend Locally (Zero API Cost)
```bash
make setup
make lint
make test
make probe
```

## 3. Start Docker Containers (`knowledgeos-net`)
```bash
# All 5 core containers: neo4j, redis, minio, lightrag, litellm
make up

# Optional local open-source LLM/embeddings
docker compose --env-file apis/.env --profile oss-local up -d
```

## 4. Run Live Probes Against LightRAG Container
```bash
cd apis && uv run python scripts/phase0/run_all.py --rag-mode http --llm litellm --embeddings litellm
```

## 5. Build ECR-Ready Backend Image
```bash
make docker-build
```
