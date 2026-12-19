"""OCR / document parsing port."""

from __future__ import annotations

from typing import Protocol

from knowledgeos.domain.models import ExtractedDocument


class OCRProvider(Protocol):
    async def extract(
        self, data: bytes, *, mime_type: str, filename: str = ""
    ) -> ExtractedDocument: ...

    async def aclose(self) -> None: ...
