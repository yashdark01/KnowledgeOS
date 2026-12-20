"""LLM generation port."""

from __future__ import annotations

from typing import Protocol

from knowledgeos.domain.models import TenantScope


class LLMProvider(Protocol):
    async def generate(
        self,
        prompt: str,
        *,
        system: str = "",
        scope: TenantScope | None = None,
        temperature: float = 0.0,
    ) -> str: ...

    async def aclose(self) -> None: ...
