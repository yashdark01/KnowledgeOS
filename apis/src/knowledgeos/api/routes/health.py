"""Health check routes (PRD §12)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from knowledgeos import __version__
from knowledgeos.api.deps import get_container
from knowledgeos.container import Container

router = APIRouter(tags=["health"])


@router.get("/health/live")
async def health_live() -> dict[str, str]:
    return {"status": "ok", "version": __version__}


@router.get("/health/ready")
async def health_ready(c: Annotated[Container, Depends(get_container)]) -> dict[str, object]:
    s = c.settings
    return {
        "status": "ready",
        "version": __version__,
        "providers": {
            "llm": s.llm_provider,
            "embeddings": s.embedding_provider,
            "repository": s.effective_repository_provider,
            "queue": s.effective_queue_provider,
            "events": s.effective_event_bus_provider,
            "rag_mode": s.rag_mode,
        },
        "aws_flags": {
            "rds": s.use_aws_rds,
            "elasticache": s.use_aws_elasticache,
            "s3": s.use_aws_s3,
            "sqs": s.use_aws_sqs,
            "sns": s.use_aws_sns,
            "eventbridge": s.use_aws_eventbridge,
            "dynamodb": s.use_aws_dynamodb,
        },
    }
