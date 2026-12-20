"""Microsoft Azure OpenAI embedding adapter (interface-ready)."""

from __future__ import annotations

from knowledgeos.domain.errors import ProviderNotConfiguredError
from knowledgeos.domain.models import TenantScope


class AzureOpenAIEmbeddings:
    def __init__(
        self,
        *,
        endpoint: str,
        api_key: str,
        api_version: str,
        deployment: str,
        dimension: int = 1536,
    ) -> None:
        if not endpoint or not api_key or not deployment:
            raise ProviderNotConfiguredError(
                "AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY, and "
                "AZURE_OPENAI_EMBED_DEPLOYMENT are required."
            )
        self._endpoint = endpoint
        self._api_version = api_version
        self._deployment = deployment
        self._dimension = dimension

    @property
    def dimension(self) -> int:
        return self._dimension

    async def embed(
        self,
        texts: list[str],
        *,
        scope: TenantScope | None = None,
    ) -> list[list[float]]:
        raise NotImplementedError("Use embedding_provider=litellm or enable Azure OpenAI SDK.")

    async def aclose(self) -> None:
        return None
