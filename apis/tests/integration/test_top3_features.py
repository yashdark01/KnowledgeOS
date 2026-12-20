"""Integration tests for TEN-08, DOC-09, and DOC-10 end-to-end."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

import pytest
from httpx import ASGITransport, AsyncClient

from knowledgeos.api.main import create_app
from knowledgeos.api.routes.connectors import get_connector_service
from knowledgeos.config import Settings
from knowledgeos.container import build_container
from knowledgeos.ports.connector import ConnectorItem
from knowledgeos.services.audit_service import AuditService
from knowledgeos.services.connector_service import ConnectorService
from knowledgeos.services.document_service import DocumentService


class _FakeConnector:
    connector_type = "https_url"

    async def list_and_fetch(self, config: dict[str, Any]) -> list[ConnectorItem]:
        return [
            ConnectorItem(
                key="https://example.com/handbook.txt",
                filename="handbook.txt",
                mime_type="text/plain",
                content=b"Employee leave policy allows 25 days.",
            )
        ]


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

    def _override_connector_svc() -> ConnectorService:
        audit = AuditService(container.repository(), container.events())
        doc_svc = DocumentService(
            container.repository(),
            container.storage(),
            container.queue(),
            container.rag(),
            audit,
        )
        return ConnectorService(
            repo=container.repository(),
            doc_svc=doc_svc,
            ocr=container.ocr(),
            audit=audit,
            connectors={"https_url": _FakeConnector()},
        )

    app.dependency_overrides[get_connector_service] = _override_connector_svc
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client
    await container.aclose()


async def _register(client: AsyncClient, email: str) -> str:
    resp = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123!", "full_name": "Tester"},
    )
    assert resp.status_code == 201
    token: str = resp.json()["access_token"]
    return token


async def test_ten08_cross_workspace_search_and_isolation(api_client: AsyncClient) -> None:
    tok_a = await _register(api_client, "alice@tena.com")
    tok_b = await _register(api_client, "bob@tenb.com")
    hdr_a = {"Authorization": f"Bearer {tok_a}"}
    hdr_b = {"Authorization": f"Bearer {tok_b}"}

    t_a = (await api_client.post("/api/v1/tenants", json={"name": "TenA"}, headers=hdr_a)).json()[
        "tenant_id"
    ]
    t_b = (await api_client.post("/api/v1/tenants", json={"name": "TenB"}, headers=hdr_b)).json()[
        "tenant_id"
    ]
    ws_hr = (
        await api_client.post(
            f"/api/v1/tenants/{t_a}/workspaces", json={"name": "HR"}, headers=hdr_a
        )
    ).json()["workspace_id"]
    ws_eng = (
        await api_client.post(
            f"/api/v1/tenants/{t_a}/workspaces", json={"name": "Engineering"}, headers=hdr_a
        )
    ).json()["workspace_id"]
    ws_b = (
        await api_client.post(
            f"/api/v1/tenants/{t_b}/workspaces", json={"name": "SecretB"}, headers=hdr_b
        )
    ).json()["workspace_id"]

    await api_client.post(
        f"/api/v1/workspaces/{ws_hr}/documents",
        json={"filename": "leave.txt", "content": "Annual leave policy is 20 days."},
        headers=hdr_a,
    )
    await api_client.post(
        f"/api/v1/workspaces/{ws_eng}/documents",
        json={"filename": "oncall.txt", "content": "Engineering leave coverage rotation."},
        headers=hdr_a,
    )

    # Search across all authorized workspaces in tenant A
    res = await api_client.post(
        f"/api/v1/tenants/{t_a}/search",
        json={"query": "leave", "mode": "hybrid"},
        headers=hdr_a,
    )
    assert res.status_code == 200
    data = res.json()
    assert {c["workspace_id"] for c in data} == {ws_hr, ws_eng}

    # Attempting to include another tenant's workspace MUST fail with 403
    forbidden = await api_client.post(
        f"/api/v1/tenants/{t_a}/search",
        json={"query": "leave", "workspace_ids": [ws_hr, ws_b]},
        headers=hdr_a,
    )
    assert forbidden.status_code == 403


async def test_doc09_bulk_upload_partial_success_and_limits(api_client: AsyncClient) -> None:
    tok = await _register(api_client, "bulk@acme.com")
    intruder_tok = await _register(api_client, "bad@evil.com")
    hdr = {"Authorization": f"Bearer {tok}"}

    t_id = (await api_client.post("/api/v1/tenants", json={"name": "BulkCo"}, headers=hdr)).json()[
        "tenant_id"
    ]
    ws_id = (
        await api_client.post(
            f"/api/v1/tenants/{t_id}/workspaces", json={"name": "Docs"}, headers=hdr
        )
    ).json()["workspace_id"]

    # Unauthorized bulk upload blocked before reading bytes
    denied = await api_client.post(
        f"/api/v1/workspaces/{ws_id}/documents/bulk-upload",
        files=[("files", ("a.txt", b"hello", "text/plain"))],
        headers={"Authorization": f"Bearer {intruder_tok}"},
    )
    assert denied.status_code == 403

    # Mixed valid + empty file -> partial success
    res = await api_client.post(
        f"/api/v1/workspaces/{ws_id}/documents/bulk-upload",
        files=[
            ("files", ("one.txt", b"First doc content", "text/plain")),
            ("files", ("empty.txt", b"", "text/plain")),
        ],
        headers=hdr,
    )
    assert res.status_code == 201
    body = res.json()
    assert body["total"] == 2
    assert body["succeeded"] == 1
    assert body["failed"] == 1

    # > 10 files rejected with 400
    too_many = [("files", (f"f{i}.txt", b"ok", "text/plain")) for i in range(11)]
    capped = await api_client.post(
        f"/api/v1/workspaces/{ws_id}/documents/bulk-upload",
        files=too_many,
        headers=hdr,
    )
    assert capped.status_code == 400


async def test_doc10_connector_crud_and_sync(api_client: AsyncClient) -> None:
    tok = await _register(api_client, "conn@acme.com")
    hdr = {"Authorization": f"Bearer {tok}"}
    t_id = (await api_client.post("/api/v1/tenants", json={"name": "ConnCo"}, headers=hdr)).json()[
        "tenant_id"
    ]
    ws_id = (
        await api_client.post(
            f"/api/v1/tenants/{t_id}/workspaces", json={"name": "Ops"}, headers=hdr
        )
    ).json()["workspace_id"]

    created = await api_client.post(
        f"/api/v1/workspaces/{ws_id}/connectors",
        json={
            "name": "Handbook Feed",
            "connector_type": "https_url",
            "config": {"urls": ["https://example.com/handbook.txt"], "api_key": "topsecret"},
        },
        headers=hdr,
    )
    assert created.status_code == 201
    assert created.json()["config"]["api_key"] == "***"
    conn_id = created.json()["connector_id"]

    listed = await api_client.get(f"/api/v1/workspaces/{ws_id}/connectors", headers=hdr)
    assert listed.status_code == 200 and len(listed.json()) == 1

    synced = await api_client.post(f"/api/v1/connectors/{conn_id}/sync", headers=hdr)
    assert synced.status_code == 200
    assert synced.json()["fetched"] == 1 and synced.json()["ingested"] == 1

    deleted = await api_client.delete(f"/api/v1/connectors/{conn_id}", headers=hdr)
    assert deleted.status_code == 200 and deleted.json()["deleted"] is True
