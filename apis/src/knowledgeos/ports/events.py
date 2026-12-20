"""Domain event bus port (log / Redis Pub/Sub / AWS SNS / AWS EventBridge)."""

from __future__ import annotations

from typing import Protocol

from knowledgeos.domain.events import DomainEvent


class EventBus(Protocol):
    async def publish_event(self, event: DomainEvent) -> None: ...

    async def aclose(self) -> None: ...
