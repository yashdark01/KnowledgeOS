"""Local open-source Ollama LLM adapter."""

from __future__ import annotations

from knowledgeos.domain.errors import ProviderNotConfiguredError
from knowledgeos.domain.models import TenantScope


class OllamaLLM:
    def __init__(self, *, base_url: str, model: str, timeout: float = 60.0) -> None:
        if not base_url:
            raise ProviderNotConfiguredError("OLLAMA_BASE_URL is required for ollama LLM adapter.")
        self._base_url = base_url
        self._model = model
        self._timeout = timeout

    async def generate(
        self,
        prompt: str,
        *,
        system: str = "",
        scope: TenantScope | None = None,
        temperature: float = 0.0,
    ) -> str:
        raise NotImplementedError("Start Ollama profile or route via llm_provider=litellm.")

    async def aclose(self) -> None:
        return None
