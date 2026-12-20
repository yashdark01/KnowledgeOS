# syntax=docker/dockerfile:1.7
# Multi-stage, non-root, AWS ECR/EC2-ready backend image for KnowledgeOS.

FROM ghcr.io/astral-sh/uv:0.5.14 AS uv_bin

FROM python:3.12-slim AS builder
COPY --from=uv_bin /uv /bin/uv
WORKDIR /app

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

COPY pyproject.toml uv.lock* ./
COPY src ./src
RUN uv sync --no-dev --frozen || uv sync --no-dev

FROM python:3.12-slim AS runtime
WORKDIR /app

RUN groupadd --system app && useradd --system --gid app --home /app app

COPY --from=builder /app/.venv /app/.venv
COPY --from=builder /app/src /app/src

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

USER app
STOPSIGNAL SIGTERM

EXPOSE 8000

CMD ["uvicorn", "knowledgeos.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
