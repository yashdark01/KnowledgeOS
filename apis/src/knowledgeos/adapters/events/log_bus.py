"""In-memory / structured-log EventBus adapter for local tests & Phase 0."""

from __future__ import annotations

from knowledgeos.domain.events import DomainEvent


class LogEventBus:
    def __init__(self) -> None:
        self.published: list[DomainEvent] = []

    async def publish_event(self, event: DomainEvent) -> None:
        self.published.append(event)

    async def aclose(self) -> None:
        return None
