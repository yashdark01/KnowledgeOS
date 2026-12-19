"""Redis Pub/Sub EventBus adapter (active local default when Redis is running)."""

from __future__ import annotations

from knowledgeos.domain.errors import ProviderNotConfiguredError
from knowledgeos.domain.events import DomainEvent


class RedisPubSubEventBus:
    def __init__(self, *, redis_url: str, channel: str = "kos:events") -> None:
        if not redis_url:
            raise ProviderNotConfiguredError("REDIS_URL is required for redis_pubsub EventBus.")
        self._redis_url = redis_url
        self._channel = channel

    async def publish_event(self, event: DomainEvent) -> None:
        raise NotImplementedError("Wire redis.asyncio PUBLISH in Phase 1/2.")

    async def aclose(self) -> None:
        return None
