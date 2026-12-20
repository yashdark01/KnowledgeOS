"""Tests for pre-signed upload URLs, ocr_enabled guard, pagination, and rate limiting."""

from __future__ import annotations

from httpx import AsyncClient

from knowledgeos.api.rate_limit import SlidingWindowRateLimiter


async def _register(client: AsyncClient, email: str) -> str:
    resp = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123!", "full_name": "Tester"},
    )
    assert resp.status_code == 201
    token: str = resp.json()["access_token"]
    return token


async def test_presigned_url_ocr_guard_and_pagination(client: AsyncClient) -> None:
    tok = await _register(client, "gaps@acme.com")
    hdr = {"Authorization": f"Bearer {tok}"}

    tenant_id = (
        await client.post("/api/v1/tenants", json={"name": "GapsCorp"}, headers=hdr)
    ).json()["tenant_id"]
    ws_id = (
        await client.post(
            f"/api/v1/tenants/{tenant_id}/workspaces",
            json={"name": "Docs"},
            headers=hdr,
        )
    ).json()["workspace_id"]

    # 1. Pre-signed upload URL returned
    sess = await client.post(
        f"/api/v1/workspaces/{ws_id}/documents/upload-session",
        json={"filename": "spec.pdf", "mime_type": "application/pdf", "size_bytes": 1024},
        headers=hdr,
    )
    assert sess.status_code == 201
    assert sess.json()["upload_url"].startswith("https://")

    # 2. Disabling OCR blocks PDF upload cleanly (400)
    await client.put(
        f"/api/v1/workspaces/{ws_id}/config",
        json={"ocr_enabled": False, "default_retrieval_mode": "hybrid"},
        headers=hdr,
    )
    blocked = await client.post(
        f"/api/v1/workspaces/{ws_id}/documents/upload",
        files={"file": ("scan.pdf", b"%PDF-1.4", "application/pdf")},
        headers=hdr,
    )
    assert blocked.status_code == 400
    assert "OCR is disabled" in blocked.json()["error"]["message"]

    # 3. Pagination on documents list
    for i in range(3):
        await client.post(
            f"/api/v1/workspaces/{ws_id}/documents",
            json={"filename": f"doc_{i}.txt", "content": f"body {i}"},
            headers=hdr,
        )
    page = await client.get(
        f"/api/v1/workspaces/{ws_id}/documents",
        params={"limit": 2, "offset": 1},
        headers=hdr,
    )
    assert page.status_code == 200 and len(page.json()) == 2


def test_sliding_window_rate_limiter() -> None:
    limiter = SlidingWindowRateLimiter()
    assert limiter.check("ip:1", limit=2, window_seconds=60)[0] is True
    assert limiter.check("ip:1", limit=2, window_seconds=60)[0] is True
    allowed, retry_after = limiter.check("ip:1", limit=2, window_seconds=60)
    assert allowed is False and retry_after >= 1
