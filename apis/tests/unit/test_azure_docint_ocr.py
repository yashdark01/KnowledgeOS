"""Unit tests for AzureDocIntelligenceOCR async REST adapter."""

from __future__ import annotations

import httpx
import pytest

from knowledgeos.adapters.ocr.azure_docint import AzureDocIntelligenceOCR
from knowledgeos.domain.errors import (
    AdapterTimeoutError,
    KnowledgeOSError,
    ProviderNotConfiguredError,
)


async def test_azure_docint_submit_poll_succeeded() -> None:
    calls = {"poll": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers.get("ocp-apim-subscription-key") == "secret-key"
        if request.method == "POST":
            return httpx.Response(
                202,
                headers={"Operation-Location": "https://azure.test/ops/123"},
            )
        calls["poll"] += 1
        if calls["poll"] == 1:
            return httpx.Response(200, json={"status": "running"})
        return httpx.Response(
            200,
            json={
                "status": "succeeded",
                "analyzeResult": {
                    "content": "Scanned contract text",
                    "pages": [{"pageNumber": 1}, {"pageNumber": 2}],
                },
            },
        )

    ocr = AzureDocIntelligenceOCR(
        endpoint="https://azure.test",
        api_key="secret-key",
        poll_interval_seconds=0.0,
        max_poll_seconds=5.0,
    )
    ocr._client = httpx.AsyncClient(
        headers={"Ocp-Apim-Subscription-Key": "secret-key"},
        transport=httpx.MockTransport(handler),
    )
    doc = await ocr.extract(b"%PDF-1.4", mime_type="application/pdf", filename="contract.pdf")
    assert doc.text == "Scanned contract text"
    assert doc.page_count == 2
    assert calls["poll"] == 2
    await ocr.aclose()


async def test_azure_docint_error_branches() -> None:
    with pytest.raises(ProviderNotConfiguredError):
        AzureDocIntelligenceOCR(endpoint="", api_key="")

    # Missing Operation-Location
    ocr = AzureDocIntelligenceOCR(
        endpoint="https://azure.test",
        api_key="k",
        poll_interval_seconds=0.0,
        max_poll_seconds=0.2,
    )
    ocr._client = httpx.AsyncClient(transport=httpx.MockTransport(lambda _r: httpx.Response(202)))
    with pytest.raises(KnowledgeOSError, match="Operation-Location"):
        await ocr.extract(b"x", mime_type="application/pdf")

    # Failed status
    def fail_handler(req: httpx.Request) -> httpx.Response:
        if req.method == "POST":
            return httpx.Response(202, headers={"Operation-Location": "https://azure.test/ops/1"})
        return httpx.Response(200, json={"status": "failed", "error": {"message": "corrupt pdf"}})

    ocr._client = httpx.AsyncClient(transport=httpx.MockTransport(fail_handler))
    with pytest.raises(KnowledgeOSError, match="corrupt pdf"):
        await ocr.extract(b"x", mime_type="application/pdf")

    # Polling deadline timeout
    def running_handler(req: httpx.Request) -> httpx.Response:
        if req.method == "POST":
            return httpx.Response(202, headers={"Operation-Location": "https://azure.test/ops/2"})
        return httpx.Response(200, json={"status": "running"})

    ocr._client = httpx.AsyncClient(transport=httpx.MockTransport(running_handler))
    with pytest.raises(AdapterTimeoutError):
        await ocr.extract(b"x", mime_type="application/pdf")
    await ocr.aclose()
