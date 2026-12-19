"""Deterministic hash-based stub embedding adapter for zero-cost offline tests."""

from __future__ import annotations

import hashlib

from knowledgeos.domain.models import TenantScope


class StubEmbeddings:
    def __init__(self, dimension: int = 8) -> None:
        self._dimension = dimension

    @property
    def dimension(self) -> int:
        return self._dimension

    async def embed(
        self,
        texts: list[str],
        *,
        scope: TenantScope | None = None,
    ) -> list[list[float]]:
        vectors: list[list[float]] = []
        for text in texts:
            digest = hashlib.sha256(text.encode("utf-8")).digest()
            vec = [digest[i % len(digest)] / 255.0 for i in range(self._dimension)]
            vectors.append(vec)
        return vectors

    async def aclose(self) -> None:
        return None
