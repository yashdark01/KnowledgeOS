"""Redis Pub/Sub EventBus adapter (local Redis or AWS ElastiCache via flag)."""

from __future__ import annotations

from typing import Any

import redis.asyncio as aioredis

from knowledgeos.domain.errors import ProviderNotConfiguredError
from knowledgeos.domain.events import DomainEvent


class RedisPubSubEventBus:
    def __init__(self, *, redis_url: str, channel: str = "kos:events") -> None:
        if not redis_url:
            raise ProviderNotConfiguredError("REDIS_URL is required for redis_pubsub EventBus.")
        self._client: Any = aioredis.from_url(redis_url, decode_responses=True)  # type: ignore[no-untyped-call]
        self._channel = channel

    async def publish_event(self, event: DomainEvent) -> None:
        await self._client.publish(self._channel, event.model_dump_json())

    async def aclose(self) -> None:
        await self._client.aclose()
