"""Phase 1 health endpoint tests."""

from __future__ import annotations

from httpx import AsyncClient


async def test_health_live_and_ready(client: AsyncClient) -> None:
    live = await client.get("/api/v1/health/live")
    assert live.status_code == 200
    assert live.json()["status"] == "ok"
    assert live.headers.get("X-Request-ID", "").startswith("req_")

    ready = await client.get("/api/v1/health/ready")
    assert ready.status_code == 200
    body = ready.json()
    assert body["status"] == "ready"
    assert body["providers"]["repository"] == "in_memory"
