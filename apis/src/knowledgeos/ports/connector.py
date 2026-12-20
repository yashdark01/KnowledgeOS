"""External storage connector port (DOC-10 — Ports & Adapters)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol


@dataclass(frozen=True)
class ConnectorItem:
    key: str
    filename: str
    mime_type: str
    content: bytes


class StorageConnector(Protocol):
    connector_type: str

    async def list_and_fetch(self, config: dict[str, Any]) -> list[ConnectorItem]:
        """List and fetch documents from an external storage source."""
        ...
