"""Microsoft Azure AI Document Intelligence OCR adapter (production swap)."""

from __future__ import annotations

from knowledgeos.domain.errors import ProviderNotConfiguredError
from knowledgeos.domain.models import ExtractedDocument


class AzureDocIntelligenceOCR:
    def __init__(self, *, endpoint: str, api_key: str) -> None:
        if not endpoint or not api_key:
            raise ProviderNotConfiguredError(
                "AZURE_DOCINT_ENDPOINT and AZURE_DOCINT_API_KEY are required."
            )
        self._endpoint = endpoint

    async def extract(
        self, data: bytes, *, mime_type: str, filename: str = ""
    ) -> ExtractedDocument:
        raise NotImplementedError(
            "Enable azure-ai-documentintelligence SDK in Phase 2 for production OCR."
        )

    async def aclose(self) -> None:
        return None
