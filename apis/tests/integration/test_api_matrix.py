"""Integration matrix tests covering REST API happy/negative paths, authz, and 429."""

from __future__ import annotations

from collections.abc import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient

from knowledgeos.api.main import create_app
from knowledgeos.config import Settings
from knowledgeos.container import build_container


@pytest.fixture
async def api_client() -> AsyncIterator[AsyncClient]:
    settings = Settings(
        _env_file=None,  # type: ignore[call-arg]
        app_env="test",
        repository_provider="in_memory",
        storage_provider="in_memory",
        queue_provider="in_memory",
        event_bus_provider="log",
        rag_mode="stub",
        llm_provider="stub",
        embedding_provider="stub",
        ocr_provider="local_oss",
        auth_provider="local_jwt",
        jwt_secret_key="test-secret-key-at-least-32-chars!!",
        rate_limit_enabled=False,
    )
    container = build_container(settings)
    app = create_app(container)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client
    await container.aclose()


async def _register(client: AsyncClient, email: str, password: str = "StrongPass123!") -> str:
    resp = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "full_name": email.split("@")[0]},
    )
    assert resp.status_code == 201, resp.text
    token: str = resp.json()["access_token"]
    return token


async def test_error_envelopes_and_request_id(api_client: AsyncClient) -> None:
    # Missing auth -> 401 with request_id header
    unauth = await api_client.get("/api/v1/tenants", headers={"X-Request-ID": "req_trace_123"})
    assert unauth.status_code == 401
    assert unauth.headers.get("X-Request-ID") == "req_trace_123"

    # Invalid registration payload -> 422
    bad_reg = await api_client.post("/api/v1/auth/register", json={"email": "not-an-email"})
    assert bad_reg.status_code == 422

    # Duplicate email -> 409 standardized envelope
    await _register(api_client, "dup@acme.com")
    dup = await api_client.post(
        "/api/v1/auth/register",
        json={"email": "dup@acme.com", "password": "StrongPass123!", "full_name": "Dup"},
    )
    assert dup.status_code == 409
    assert dup.json()["error"]["code"] == "RESOURCE_CONFLICT"
    assert dup.json()["error"]["request_id"]

    # Wrong password -> 401 standardized envelope
    bad_login = await api_client.post(
        "/api/v1/auth/login",
        json={"email": "dup@acme.com", "password": "WrongPassword!"},
    )
    assert bad_login.status_code == 401
    assert bad_login.json()["error"]["code"] == "AUTHENTICATION_FAILED"


async def test_upload_authorizes_before_ocr(api_client: AsyncClient) -> None:
    owner_tok = await _register(api_client, "owner@acme.com")
    intruder_tok = await _register(api_client, "intruder@evil.com")
    owner_hdr = {"Authorization": f"Bearer {owner_tok}"}
    intruder_hdr = {"Authorization": f"Bearer {intruder_tok}"}

    t_id = (
        await api_client.post("/api/v1/tenants", json={"name": "SecureCorp"}, headers=owner_hdr)
    ).json()["tenant_id"]
    ws_id = (
        await api_client.post(
            f"/api/v1/tenants/{t_id}/workspaces",
            json={"name": "Vault"},
            headers=owner_hdr,
        )
    ).json()["workspace_id"]

    # Disable OCR — intruder MUST receive 403 ACCESS_DENIED, NOT 400 OCR disabled!
    await api_client.put(
        f"/api/v1/workspaces/{ws_id}/config",
        json={"ocr_enabled": False, "default_retrieval_mode": "hybrid"},
        headers=owner_hdr,
    )
    probe = await api_client.post(
        f"/api/v1/workspaces/{ws_id}/documents/upload",
        files={"file": ("secret.pdf", b"%PDF-1.4 corrupt", "application/pdf")},
        headers=intruder_hdr,
    )
    assert probe.status_code == 403
    assert probe.json()["error"]["code"] == "ACCESS_DENIED"


async def test_cross_tenant_isolation_and_not_found(api_client: AsyncClient) -> None:
    tok_a = await _register(api_client, "alice@alpha.com")
    tok_b = await _register(api_client, "bob@beta.com")
    hdr_a = {"Authorization": f"Bearer {tok_a}"}
    hdr_b = {"Authorization": f"Bearer {tok_b}"}

    # Tenant & workspace pagination
    t_a = (await api_client.post("/api/v1/tenants", json={"name": "Alpha"}, headers=hdr_a)).json()[
        "tenant_id"
    ]
    ws_a = (
        await api_client.post(
            f"/api/v1/tenants/{t_a}/workspaces", json={"name": "Eng"}, headers=hdr_a
        )
    ).json()["workspace_id"]

    # Non-existent tenant returns 403 (anti-enumeration); missing workspace returns 404
    assert (await api_client.get("/api/v1/tenants/ten_missing", headers=hdr_a)).status_code in {
        403,
        404,
    }
    assert (await api_client.get("/api/v1/workspaces/ws_missing", headers=hdr_a)).status_code == 404

    # Cross-tenant access -> 403
    assert (await api_client.get(f"/api/v1/tenants/{t_a}", headers=hdr_b)).status_code == 403
    assert (
        await api_client.get(f"/api/v1/workspaces/{ws_a}/documents", headers=hdr_b)
    ).status_code == 403

    # Full doc -> query -> evidence -> delete lifecycle
    doc = await api_client.post(
        f"/api/v1/workspaces/{ws_a}/documents",
        json={"filename": "runbook.txt", "content": "Restart service using make api."},
        headers=hdr_a,
    )
    assert doc.status_code == 201
    doc_id = doc.json()["document_id"]

    status_resp = await api_client.get(f"/api/v1/documents/{doc_id}/status", headers=hdr_a)
    assert status_resp.status_code == 200

    ev = await api_client.post(
        f"/api/v1/workspaces/{ws_a}/search",
        json={"query": "restart", "mode": "hybrid"},
        headers=hdr_a,
    )
    assert ev.status_code == 200

    del_resp = await api_client.delete(f"/api/v1/documents/{doc_id}", headers=hdr_a)
    assert del_resp.status_code == 200


async def test_rate_limit_middleware_returns_429() -> None:
    settings = Settings(
        _env_file=None,  # type: ignore[call-arg]
        app_env="test",
        repository_provider="in_memory",
        storage_provider="in_memory",
        queue_provider="in_memory",
        event_bus_provider="log",
        rag_mode="stub",
        llm_provider="stub",
        embedding_provider="stub",
        ocr_provider="local_oss",
        auth_provider="local_jwt",
        jwt_secret_key="test-secret-key-at-least-32-chars!!",
        rate_limit_enabled=True,
    )
    container = build_container(settings)
    app = create_app(container)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        for _ in range(20):
            r = await client.post(
                "/api/v1/auth/login",
                json={"email": "nobody@acme.com", "password": "wrong"},
            )
            assert r.status_code == 401
        blocked = await client.post(
            "/api/v1/auth/login",
            json={"email": "nobody@acme.com", "password": "wrong"},
        )
        assert blocked.status_code == 429
        assert blocked.json()["error"]["code"] == "RATE_LIMITED"
        assert int(blocked.headers["Retry-After"]) >= 1
    await container.aclose()
