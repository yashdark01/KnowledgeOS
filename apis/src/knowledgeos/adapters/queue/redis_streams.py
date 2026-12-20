"""Redis Streams durable queue adapter (local Redis or AWS ElastiCache via flag)."""

from __future__ import annotations

from typing import Any

import redis.asyncio as aioredis

from knowledgeos.domain.errors import ProviderNotConfiguredError
from knowledgeos.domain.events import MessageEnvelope


class RedisStreamsQueue:
    def __init__(
        self,
        *,
        redis_url: str,
        stream: str = "kos:ingestion",
        dlq_stream: str = "kos:ingestion:dlq",
        group: str = "kos-workers",
        consumer: str = "worker-1",
    ) -> None:
        if not redis_url:
            raise ProviderNotConfiguredError("REDIS_URL is required for redis_streams queue.")
        self._client: Any = aioredis.from_url(redis_url, decode_responses=True)  # type: ignore[no-untyped-call]
        self._stream = stream
        self._dlq_stream = dlq_stream
        self._group = group
        self._consumer = consumer
        self._msg_ids: dict[str, str] = {}
        self._group_ready = False

    async def _ensure_group(self) -> None:
        if self._group_ready:
            return
        try:
            await self._client.xgroup_create(self._stream, self._group, id="0", mkstream=True)
        except Exception as exc:
            if "BUSYGROUP" not in str(exc):
                raise
        self._group_ready = True

    async def publish(self, message: MessageEnvelope) -> str:
        await self._ensure_group()
        await self._client.xadd(self._stream, {"envelope": message.model_dump_json()})
        return message.job_id

    async def receive(self, *, max_messages: int = 1) -> list[MessageEnvelope]:
        await self._ensure_group()
        resp = await self._client.xreadgroup(
            self._group,
            self._consumer,
            streams={self._stream: ">"},
            count=max_messages,
            block=1000,
        )
        envelopes: list[MessageEnvelope] = []
        for _stream_name, entries in resp or []:
            for entry_id, fields in entries:
                raw = fields.get("envelope")
                if raw:
                    env = MessageEnvelope.model_validate_json(raw)
                    self._msg_ids[env.job_id] = entry_id
                    envelopes.append(env)
        return envelopes

    async def ack(self, job_id: str) -> None:
        entry_id = self._msg_ids.pop(job_id, None)
        if entry_id:
            await self._client.xack(self._stream, self._group, entry_id)

    async def nack_to_dlq(self, message: MessageEnvelope, *, reason: str) -> None:
        await self._client.xadd(
            self._dlq_stream,
            {"envelope": message.model_dump_json(), "reason": reason},
        )
        await self.ack(message.job_id)

    async def aclose(self) -> None:
        await self._client.aclose()
