"""Work queue port (in-memory / Redis Streams / AWS SQS + DLQ)."""

from __future__ import annotations

from typing import Protocol

from knowledgeos.domain.events import MessageEnvelope


class MessageQueue(Protocol):
    async def publish(self, message: MessageEnvelope) -> str: ...

    async def receive(self, *, max_messages: int = 1) -> list[MessageEnvelope]: ...

    async def ack(self, job_id: str) -> None: ...

    async def nack_to_dlq(self, message: MessageEnvelope, *, reason: str) -> None: ...

    async def aclose(self) -> None: ...
