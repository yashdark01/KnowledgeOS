"""In-memory ObjectStorage adapter for zero-infra CI & unit tests."""

from __future__ import annotations

from knowledgeos.domain.errors import NotFoundError


class InMemoryObjectStorage:
    def __init__(self) -> None:
        self._objects: dict[str, bytes] = {}

    async def put(
        self, key: str, data: bytes, *, content_type: str = "application/octet-stream"
    ) -> None:
        self._objects[key] = data

    async def get(self, key: str) -> bytes:
        if key not in self._objects:
            raise NotFoundError(f"Object '{key}' not found.")
        return self._objects[key]

    async def delete(self, key: str) -> None:
        self._objects.pop(key, None)

    async def presign_put(
        self, key: str, *, content_type: str = "application/octet-stream", expires_in: int = 900
    ) -> str:
        return f"https://in-memory.local/upload/{key}?expires_in={expires_in}"

    async def aclose(self) -> None:
        return None
