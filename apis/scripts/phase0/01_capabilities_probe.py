"""Probe 01: Inspect active RAGStore capabilities and supported retrieval modes."""

from __future__ import annotations

import asyncio
from typing import Any

from knowledgeos.container import Container, build_container


async def run_probe(container: Container) -> dict[str, Any]:
    caps = await container.rag().capabilities()
    return {
        "probe": "01_capabilities",
        "passed": bool(caps.supported_modes),
        "capabilities": caps.model_dump(),
    }


if __name__ == "__main__":
    print(asyncio.run(run_probe(build_container())))
