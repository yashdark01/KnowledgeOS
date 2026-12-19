"""LiteLLM Gateway embedding adapter."""

from __future__ import annotations

from typing import Any

import httpx

from knowledgeos.domain.errors import AdapterTimeoutError, ProviderNotConfiguredError
from knowledgeos.domain.models import TenantScope


class LiteLLMGatewayEmbeddings:
    def __init__(
        self,
        *,
        base_url: str,
        api_key: str,
        model: str,
        dimension: int = 1536,
        timeout: float = 30.0,
    ) -> None:
        if not base_url:
            raise ProviderNotConfiguredError(
                "LITELLM_BASE_URL is required for litellm embedding adapter."
            )
        self._model = model
        self._dimension = dimension
        headers: dict[str, str] = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        self._client = httpx.AsyncClient(
            base_url=base_url.rstrip("/"),
            headers=headers,
            timeout=timeout,
        )

    @property
    def dimension(self) -> int:
        return self._dimension

    async def embed(
        self,
        texts: list[str],
        *,
        scope: TenantScope | None = None,
    ) -> list[list[float]]:
        payload: dict[str, Any] = {"model": self._model, "input": texts}
        if scope:
            payload["metadata"] = {
                "tenant_id": scope.tenant_id,
                "workspace_id": scope.workspace_id,
                "trace_id": scope.trace_id,
            }
        try:
            resp = await self._client.post("/v1/embeddings", json=payload)
            resp.raise_for_status()
        except httpx.TimeoutException as exc:
            raise AdapterTimeoutError("LiteLLM embedding request timed out.") from exc
        data = resp.json()
        return [item["embedding"] for item in data["data"]]

    async def aclose(self) -> None:
        await self._client.aclose()
