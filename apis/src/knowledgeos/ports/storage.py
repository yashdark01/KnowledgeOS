"""Object storage port (MinIO / AWS S3 / Azure Blob)."""

from __future__ import annotations

from typing import Protocol


class ObjectStorage(Protocol):
    async def put(
        self, key: str, data: bytes, *, content_type: str = "application/octet-stream"
    ) -> None: ...

    async def get(self, key: str) -> bytes: ...

    async def delete(self, key: str) -> None: ...

    async def presign_put(
        self, key: str, *, content_type: str = "application/octet-stream", expires_in: int = 900
    ) -> str: ...

    async def aclose(self) -> None: ...
