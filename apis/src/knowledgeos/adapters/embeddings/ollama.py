"""Local open-source Ollama embedding adapter (interface-ready)."""

from __future__ import annotations

from knowledgeos.domain.errors import ProviderNotConfiguredError
from knowledgeos.domain.models import TenantScope


class OllamaEmbeddings:
    def __init__(self, *, base_url: str, model: str, dimension: int = 768) -> None:
        if not base_url:
            raise ProviderNotConfiguredError("OLLAMA_BASE_URL is required for ollama embeddings.")
        self._base_url = base_url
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
        raise NotImplementedError("Start Ollama profile or route via embedding_provider=litellm.")

    async def aclose(self) -> None:
        return None
