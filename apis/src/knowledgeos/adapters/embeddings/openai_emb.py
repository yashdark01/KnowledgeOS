"""Direct OpenAI embedding adapter (interface-ready)."""

from __future__ import annotations

from knowledgeos.domain.errors import ProviderNotConfiguredError
from knowledgeos.domain.models import TenantScope


class OpenAIEmbeddings:
    def __init__(self, *, api_key: str, model: str, dimension: int = 1536) -> None:
        if not api_key:
            raise ProviderNotConfiguredError("OPENAI_API_KEY is required for openai embeddings.")
        self._model = model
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
        raise NotImplementedError("Use embedding_provider=litellm or enable OpenAI SDK.")

    async def aclose(self) -> None:
        return None
