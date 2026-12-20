# Phase 0–3 Backend Runbook

## Prerequisites
- `uv` (Python 3.12 managed automatically)
- Docker & Docker Compose
- Node.js / npm (for `web/`)

## 1. Environment Setup (No root `.env` — only `apis/` & `web/`)
```bash
cp apis/.env.example apis/.env # Backend, USE_AWS_* flags, Compose vars & LiteLLM keys
cp web/.env.example web/.env.local
```

## 2. Install & Verify Connections
```bash
make setup
cd apis && .venv/bin/python scripts/phase0/check_connections.py
.venv/bin/python scripts/phase0/check_llm_keys.py && cd ..
```

## 3. Start All 5 Docker Containers (`knowledgeos-net`)
```bash
# Default: kos-neo4j, kos-redis, kos-minio, kos-lightrag, kos-litellm
make up

# Optional local open-source LLM/embeddings
docker compose --env-file apis/.env --profile oss-local up -d
```

## 4. Database Migrations & Servers
```bash
make migrate   # Runs Alembic (0001 + 0002) against Supabase PG (or AWS RDS if USE_AWS_RDS=true)
make api       # FastAPI on http://127.0.0.1:8000/docs
make web       # Next.js on http://127.0.0.1:3000
```

## 5. Verification & Image Build
```bash
make probe         # Phase 0 stub-mode probes (01–04)
make test          # All Phase 0 + 1 + 3 pytest suites (20 tests)
make lint          # ruff check + mypy --strict
make docker-build  # Build AWS ECR-ready backend image
```
