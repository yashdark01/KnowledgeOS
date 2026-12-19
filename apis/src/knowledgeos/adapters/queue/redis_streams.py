"""Redis Streams queue adapter (local/dev durable queue before optional AWS SQS swap)."""

from __future__ import annotations

from knowledgeos.domain.errors import ProviderNotConfiguredError
from knowledgeos.domain.events import MessageEnvelope


class RedisStreamsQueue:
    def __init__(self, *, redis_url: str, stream: str = "kos:ingestion") -> None:
        if not redis_url:
            raise ProviderNotConfiguredError("REDIS_URL is required for redis_streams queue.")
        self._redis_url = redis_url
        self._stream = stream

    async def publish(self, message: MessageEnvelope) -> str:
        raise NotImplementedError("Wire redis.asyncio XADD/XREADGROUP in Phase 2.")

    async def receive(self, *, max_messages: int = 1) -> list[MessageEnvelope]:
        raise NotImplementedError("Wire redis.asyncio XADD/XREADGROUP in Phase 2.")

    async def ack(self, job_id: str) -> None:
        raise NotImplementedError("Wire redis.asyncio XACK in Phase 2.")

    async def nack_to_dlq(self, message: MessageEnvelope, *, reason: str) -> None:
        raise NotImplementedError("Wire DLQ stream XADD in Phase 2.")

    async def aclose(self) -> None:
        return None
