"""Microsoft Azure AI Document Intelligence REST OCR adapter (production swap).

Uses the v4.0 Analyze Document REST API (`2024-11-30`) over `httpx.AsyncClient` so
no heavy SDK is required. Select via `OCR_PROVIDER=azure_docint`.
"""

from __future__ import annotations

import asyncio
from time import monotonic

import httpx

from knowledgeos.domain.errors import (
    AdapterTimeoutError,
    KnowledgeOSError,
    ProviderNotConfiguredError,
)
from knowledgeos.domain.models import ExtractedDocument


class AzureDocIntelligenceOCR:
    def __init__(
        self,
        *,
        endpoint: str,
        api_key: str,
        api_version: str = "2024-11-30",
        model_id: str = "prebuilt-layout",
        poll_interval_seconds: float = 0.5,
        max_poll_seconds: float = 60.0,
        timeout: float = 30.0,
    ) -> None:
        if not endpoint or not api_key:
            raise ProviderNotConfiguredError(
                "AZURE_DOCINT_ENDPOINT and AZURE_DOCINT_API_KEY are required."
            )
        self._endpoint = endpoint.rstrip("/")
        self._api_key = api_key
        self._api_version = api_version
        self._model_id = model_id
        self._poll_interval = max(0.0, poll_interval_seconds)
        self._max_poll = max(0.1, max_poll_seconds)
        self._client = httpx.AsyncClient(
            headers={"Ocp-Apim-Subscription-Key": self._api_key},
            timeout=timeout,
        )

    async def extract(
        self, data: bytes, *, mime_type: str, filename: str = ""
    ) -> ExtractedDocument:
        analyze_url = (
            f"{self._endpoint}/documentintelligence/documentModels/"
            f"{self._model_id}:analyze?api-version={self._api_version}"
        )
        try:
            submit_resp = await self._client.post(
                analyze_url,
                content=data,
                headers={"Content-Type": mime_type or "application/octet-stream"},
            )
        except httpx.TimeoutException as exc:
            raise AdapterTimeoutError("Azure Document Intelligence submit timed out.") from exc

        if submit_resp.status_code >= 400:
            raise KnowledgeOSError(
                f"Azure Document Intelligence submit failed ({submit_resp.status_code})."
            )

        op_url = submit_resp.headers.get("Operation-Location") or submit_resp.headers.get(
            "operation-location"
        )
        if not op_url:
            raise KnowledgeOSError(
                "Azure Document Intelligence response missing Operation-Location header."
            )

        deadline = monotonic() + self._max_poll
        while monotonic() < deadline:
            try:
                poll_resp = await self._client.get(op_url)
            except httpx.TimeoutException as exc:
                raise AdapterTimeoutError("Azure Document Intelligence poll timed out.") from exc
            if poll_resp.status_code >= 400:
                raise KnowledgeOSError(
                    f"Azure Document Intelligence poll failed ({poll_resp.status_code})."
                )
            body = poll_resp.json()
            status = str(body.get("status", "")).lower()
            if status == "succeeded":
                result = body.get("analyzeResult") or {}
                content = str(result.get("content") or "")
                pages = result.get("pages") or []
                return ExtractedDocument(
                    text=content,
                    page_count=max(1, len(pages)),
                    provider="azure_docint",
                    metadata={"filename": filename, "mime_type": mime_type},
                )
            if status == "failed":
                err = body.get("error") or {}
                msg = str(err.get("message") or "analysis failed")
                raise KnowledgeOSError(f"Azure Document Intelligence error: {msg}")
            if self._poll_interval > 0:
                await asyncio.sleep(self._poll_interval)

        raise AdapterTimeoutError(
            f"Azure Document Intelligence analysis exceeded {self._max_poll}s deadline."
        )

    async def aclose(self) -> None:
        await self._client.aclose()
