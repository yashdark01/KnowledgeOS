"""Azure Blob Storage adapter (interface-ready production swap)."""

from __future__ import annotations

from knowledgeos.domain.errors import ProviderNotConfiguredError


class AzureBlobStorage:
    def __init__(self, *, account_url: str, container: str) -> None:
        if not account_url or not container:
            raise ProviderNotConfiguredError(
                "AZURE_BLOB_ACCOUNT_URL and AZURE_BLOB_CONTAINER are required."
            )
        self._account_url = account_url
        self._container = container

    async def put(
        self, key: str, data: bytes, *, content_type: str = "application/octet-stream"
    ) -> None:
        raise NotImplementedError("Wire azure-storage-blob SDK when Azure Blob is enabled.")

    async def get(self, key: str) -> bytes:
        raise NotImplementedError("Wire azure-storage-blob SDK when Azure Blob is enabled.")

    async def delete(self, key: str) -> None:
        raise NotImplementedError("Wire azure-storage-blob SDK when Azure Blob is enabled.")

    async def presign_put(
        self, key: str, *, content_type: str = "application/octet-stream", expires_in: int = 900
    ) -> str:
        raise NotImplementedError("Wire Azure Blob SAS URL when Azure Blob is enabled.")

    async def aclose(self) -> None:
        return None
