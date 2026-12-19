"""Broker-agnostic JSON envelopes for async queues and domain events.

Allows swapping Redis Streams <-> AWS SQS and Redis Pub/Sub <-> AWS SNS/EventBridge
with zero changes to producers or consumers.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class MessageEnvelope(BaseModel):
    """Work-queue message carrying references only (never document binaries)."""

    job_id: str = Field(default_factory=lambda: f"job_{uuid4().hex}")
    job_type: str
    tenant_id: str
    workspace_id: str
    document_id: str
    object_key: str
    idempotency_key: str
    attempt: int = 1
    trace_id: str = Field(default_factory=lambda: f"trace_{uuid4().hex}")
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    payload: dict[str, Any] = Field(default_factory=dict)


class DomainEvent(BaseModel):
    """Published lifecycle event (audit, notifications, future integrations)."""

    event_id: str = Field(default_factory=lambda: f"evt_{uuid4().hex}")
    event_type: str
    tenant_id: str
    workspace_id: str | None = None
    actor_id: str | None = None
    trace_id: str = Field(default_factory=lambda: f"trace_{uuid4().hex}")
    occurred_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    data: dict[str, Any] = Field(default_factory=dict)
