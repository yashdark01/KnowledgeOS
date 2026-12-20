"""LiteLLM Gateway middleware adapter (OpenAI-compatible proxy).

Propagates tenant_id, workspace_id, and trace_id metadata on every request so
LiteLLM can apply per-tenant rate limits, scoped caching, fallback, and cost tracking.
"""

from __future__ import annotations

from typing import Any

import httpx

from knowledgeos.domain.errors import AdapterTimeoutError, ProviderNotConfiguredError
from knowledgeos.domain.models import TenantScope


class LiteLLMGatewayLLM:
    def __init__(
        self,
        *,
        base_url: str,
        api_key: str,
        model: str,
        timeout: float = 30.0,
    ) -> None:
        if not base_url:
            raise ProviderNotConfiguredError(
                "LITELLM_BASE_URL is required for litellm LLM adapter."
            )
        self._model = model
        headers: dict[str, str] = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        self._client = httpx.AsyncClient(
            base_url=base_url.rstrip("/"),
            headers=headers,
            timeout=timeout,
        )

    async def generate(
        self,
        prompt: str,
        *,
        system: str = "",
        scope: TenantScope | None = None,
        temperature: float = 0.0,
    ) -> str:
        messages: list[dict[str, str]] = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        payload: dict[str, Any] = {
            "model": self._model,
            "messages": messages,
            "temperature": temperature,
        }
        headers: dict[str, str] = {}
        if scope:
            payload["metadata"] = {
                "tenant_id": scope.tenant_id,
                "workspace_id": scope.workspace_id,
                "namespace": scope.namespace,
                "trace_id": scope.trace_id,
            }
            headers["x-litellm-tenant-id"] = scope.tenant_id

        try:
            resp = await self._client.post("/v1/chat/completions", json=payload, headers=headers)
            resp.raise_for_status()
        except httpx.TimeoutException as exc:
            raise AdapterTimeoutError("LiteLLM gateway request timed out.") from exc

        data = resp.json()
        return str(data["choices"][0]["message"]["content"])

    async def aclose(self) -> None:
        await self._client.aclose()
