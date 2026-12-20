"""Embedding generation port."""

from __future__ import annotations

from typing import Protocol

from knowledgeos.domain.models import TenantScope


class EmbeddingProvider(Protocol):
    @property
    def dimension(self) -> int: ...

    async def embed(
        self,
        texts: list[str],
        *,
        scope: TenantScope | None = None,
    ) -> list[list[float]]: ...

    async def aclose(self) -> None: ...
