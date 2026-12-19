"""In-memory queue adapter for fast unit tests and Phase 0 local verification."""

from __future__ import annotations

from collections import deque

from knowledgeos.domain.events import MessageEnvelope


class InMemoryQueue:
    def __init__(self) -> None:
        self._pending: deque[MessageEnvelope] = deque()
        self._in_flight: dict[str, MessageEnvelope] = {}
        self.dlq: list[tuple[MessageEnvelope, str]] = []

    async def publish(self, message: MessageEnvelope) -> str:
        self._pending.append(message)
        return message.job_id

    async def receive(self, *, max_messages: int = 1) -> list[MessageEnvelope]:
        batch: list[MessageEnvelope] = []
        while self._pending and len(batch) < max_messages:
            msg = self._pending.popleft()
            self._in_flight[msg.job_id] = msg
            batch.append(msg)
        return batch

    async def ack(self, job_id: str) -> None:
        self._in_flight.pop(job_id, None)

    async def nack_to_dlq(self, message: MessageEnvelope, *, reason: str) -> None:
        self._in_flight.pop(message.job_id, None)
        self.dlq.append((message, reason))

    async def aclose(self) -> None:
        return None
