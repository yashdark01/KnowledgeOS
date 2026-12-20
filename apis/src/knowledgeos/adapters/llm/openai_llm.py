"""Direct OpenAI LLM adapter (interface-ready; prefer LiteLLM gateway in production)."""

from __future__ import annotations

from knowledgeos.domain.errors import ProviderNotConfiguredError
from knowledgeos.domain.models import TenantScope


class OpenAILLM:
    def __init__(self, *, api_key: str, model: str, timeout: float = 30.0) -> None:
        if not api_key:
            raise ProviderNotConfiguredError("OPENAI_API_KEY is required for openai LLM adapter.")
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
        raise NotImplementedError(
            "Enable direct OpenAI SDK call or route via llm_provider=litellm."
        )

    async def aclose(self) -> None:
        return None
