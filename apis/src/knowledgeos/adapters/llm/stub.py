"""Deterministic stub LLM adapter for zero-cost local/CI verification."""

from __future__ import annotations

from knowledgeos.domain.models import TenantScope


class StubLLM:
    def __init__(self, prefix: str = "[stub-llm]") -> None:
        self._prefix = prefix

    async def generate(
        self,
        prompt: str,
        *,
        system: str = "",
        scope: TenantScope | None = None,
        temperature: float = 0.0,
    ) -> str:
        ns = scope.namespace if scope else "unscoped"
        summary = " ".join(prompt.strip().split())[:200]
        return f"{self._prefix} scope={ns} response={summary}"

    async def aclose(self) -> None:
        return None
