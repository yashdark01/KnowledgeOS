"""Phase 4 Governance tests: versions, config, usage, filtered audit, archive, upload."""

from __future__ import annotations

from httpx import AsyncClient


async def _register(client: AsyncClient, email: str, name: str) -> str:
    resp = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123!", "full_name": name},
    )
    assert resp.status_code == 201
    token: str = resp.json()["access_token"]
    return token


async def test_phase4_governance_versions_config_usage_audit_and_archive(
    client: AsyncClient,
) -> None:
    admin_tok = await _register(client, "gov-admin@acme.com", "Gov Admin")
    reader_tok = await _register(client, "gov-reader@acme.com", "Gov Reader")
    admin_hdr = {"Authorization": f"Bearer {admin_tok}"}
    reader_hdr = {"Authorization": f"Bearer {reader_tok}"}

    tenant_id = (
        await client.post("/api/v1/tenants", json={"name": "GovCorp"}, headers=admin_hdr)
    ).json()["tenant_id"]
    ws_id = (
        await client.post(
            f"/api/v1/tenants/{tenant_id}/workspaces",
            json={"name": "Legal", "category": "legal"},
            headers=admin_hdr,
        )
    ).json()["workspace_id"]
    await client.post(
        f"/api/v1/workspaces/{ws_id}/members",
        json={"email": "gov-reader@acme.com", "role": "reader"},
        headers=admin_hdr,
    )

    # 1. Multipart file upload (text/plain fast path) creates v1
    up = await client.post(
        f"/api/v1/workspaces/{ws_id}/documents/upload",
        files={"file": ("contract.txt", b"Standard NDA retention is 7 years.", "text/plain")},
        headers=admin_hdr,
    )
    assert up.status_code == 201
    doc_id = up.json()["document_id"]

    # 2. Reprocess creates v2 -> versions endpoint returns [v2, v1]
    await client.post(f"/api/v1/documents/{doc_id}/reprocess", headers=admin_hdr)
    versions = await client.get(f"/api/v1/documents/{doc_id}/versions", headers=reader_hdr)
    assert versions.status_code == 200
    assert [v["version_number"] for v in versions.json()] == [2, 1]

    # 3. Workspace knowledge config (reader denied PUT, admin succeeds)
    assert (
        await client.put(
            f"/api/v1/workspaces/{ws_id}/config",
            json={"default_retrieval_mode": "vector", "retention_days": 180},
            headers=reader_hdr,
        )
    ).status_code == 403
    cfg = await client.put(
        f"/api/v1/workspaces/{ws_id}/config",
        json={
            "default_retrieval_mode": "vector",
            "llm_model_alias": "kos-chat-free",
            "embedding_model_alias": "kos-embed-free",
            "ocr_enabled": True,
            "retention_days": 180,
        },
        headers=admin_hdr,
    )
    assert cfg.status_code == 200 and cfg.json()["retention_days"] == 180
    got_cfg = await client.get(f"/api/v1/workspaces/{ws_id}/config", headers=reader_hdr)
    assert got_cfg.status_code == 200 and got_cfg.json()["default_retrieval_mode"] == "vector"

    # 4. Run query -> usage summary increments
    q = await client.post(
        f"/api/v1/workspaces/{ws_id}/queries",
        json={"question": "NDA retention years", "mode": "hybrid"},
        headers=reader_hdr,
    )
    assert q.status_code == 201
    usage = await client.get(f"/api/v1/tenants/{tenant_id}/usage", headers=admin_hdr)
    assert usage.status_code == 200
    assert usage.json()["total_operations"] == 1
    assert usage.json()["total_prompt_tokens"] > 0

    # 5. Filtered audit search
    filtered = await client.get(
        f"/api/v1/tenants/{tenant_id}/audit-events",
        params={"action": "workspace.config_updated", "workspace_id": ws_id},
        headers=admin_hdr,
    )
    assert filtered.status_code == 200
    assert len(filtered.json()) == 1
    assert filtered.json()[0]["action"] == "workspace.config_updated"

    # 6. Archive workspace blocks new uploads & queries
    arch = await client.post(f"/api/v1/workspaces/{ws_id}/archive", headers=admin_hdr)
    assert arch.status_code == 200 and arch.json()["status"] == "archived"

    blocked_doc = await client.post(
        f"/api/v1/workspaces/{ws_id}/documents",
        json={"filename": "new.txt", "content": "should fail"},
        headers=admin_hdr,
    )
    assert blocked_doc.status_code == 400
    blocked_q = await client.post(
        f"/api/v1/workspaces/{ws_id}/queries",
        json={"question": "NDA retention"},
        headers=reader_hdr,
    )
    assert blocked_q.status_code == 400
