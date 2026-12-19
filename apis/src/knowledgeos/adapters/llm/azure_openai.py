"""Microsoft Azure OpenAI LLM adapter (interface-ready for production instances)."""

from __future__ import annotations

from knowledgeos.domain.errors import ProviderNotConfiguredError
from knowledgeos.domain.models import TenantScope


class AzureOpenAILLM:
    def __init__(
        self,
        *,
        endpoint: str,
        api_key: str,
        api_version: str,
        deployment: str,
    ) -> None:
        if not endpoint or not api_key or not deployment:
            raise ProviderNotConfiguredError(
                "AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY, and "
                "AZURE_OPENAI_CHAT_DEPLOYMENT are required."
            )
        self._endpoint = endpoint
        self._api_version = api_version
        self._deployment = deployment

    async def generate(
        self,
        prompt: str,
        *,
        system: str = "",
        scope: TenantScope | None = None,
        temperature: float = 0.0,
    ) -> str:
        raise NotImplementedError("Enable Azure OpenAI SDK call or route via llm_provider=litellm.")

    async def aclose(self) -> None:
        return None
