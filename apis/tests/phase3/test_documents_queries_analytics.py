"""End-to-end tests for all 8 Document, 5 Query/Search/Feedback, and 1 Analytics endpoints."""

from __future__ import annotations

from httpx import AsyncClient


async def _register(client: AsyncClient, email: str, name: str) -> tuple[str, str]:
    resp = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123!", "full_name": name},
    )
    assert resp.status_code == 201
    body = resp.json()
    return body["access_token"], body["user"]["user_id"]


async def test_full_documents_queries_feedback_and_analytics_flow(client: AsyncClient) -> None:
    admin_tok, _ = await _register(client, "admin@acme.com", "Admin")
    reader_tok, _ = await _register(client, "reader@acme.com", "Reader")
    outsider_tok, _ = await _register(client, "outsider@other.com", "Outsider")

    admin_hdr = {"Authorization": f"Bearer {admin_tok}"}
    reader_hdr = {"Authorization": f"Bearer {reader_tok}"}
    outsider_hdr = {"Authorization": f"Bearer {outsider_tok}"}

    # Tenant + HR & Finance workspaces
    ten = await client.post("/api/v1/tenants", json={"name": "Acme"}, headers=admin_hdr)
    tenant_id = ten.json()["tenant_id"]

    hr_ws = (
        await client.post(
            f"/api/v1/tenants/{tenant_id}/workspaces",
            json={"name": "HR", "category": "hr"},
            headers=admin_hdr,
        )
    ).json()
    fin_ws = (
        await client.post(
            f"/api/v1/tenants/{tenant_id}/workspaces",
            json={"name": "Finance", "category": "finance"},
            headers=admin_hdr,
        )
    ).json()
    hr_id, fin_id = hr_ws["workspace_id"], fin_ws["workspace_id"]

    await client.post(
        f"/api/v1/workspaces/{hr_id}/members",
        json={"email": "reader@acme.com", "role": "reader"},
        headers=admin_hdr,
    )

    # 1. Upload session (contributor+ only -> reader denied 403)
    denied_sess = await client.post(
        f"/api/v1/workspaces/{hr_id}/documents/upload-session",
        json={"filename": "handbook.txt", "mime_type": "text/plain", "size_bytes": 120},
        headers=reader_hdr,
    )
    assert denied_sess.status_code == 403

    sess = await client.post(
        f"/api/v1/workspaces/{hr_id}/documents/upload-session",
        json={"filename": "handbook.txt", "mime_type": "text/plain", "size_bytes": 120},
        headers=admin_hdr,
    )
    assert sess.status_code == 201
    assert sess.json()["object_key"].startswith(f"{tenant_id}/{hr_id}/")

    # 2. Register & index document
    doc = await client.post(
        f"/api/v1/workspaces/{hr_id}/documents",
        json={
            "filename": "handbook.txt",
            "mime_type": "text/plain",
            "content": "Entity: LeavePolicy\nAnnual paid leave is 24 days for full-time staff.",
        },
        headers=admin_hdr,
    )
    assert doc.status_code == 201
    doc_id = doc.json()["document_id"]
    assert doc.json()["status"] == "indexed"

    # 3. List, get, status
    listed = await client.get(f"/api/v1/workspaces/{hr_id}/documents", headers=reader_hdr)
    assert listed.status_code == 200 and len(listed.json()) == 1
    assert (await client.get(f"/api/v1/documents/{doc_id}", headers=reader_hdr)).status_code == 200
    status_resp = await client.get(f"/api/v1/documents/{doc_id}/status", headers=reader_hdr)
    assert status_resp.status_code == 200 and status_resp.json()["status"] == "indexed"

    # 4. Reprocess bumps version; retry on queued/indexed rejects cleanly (400)
    reproc = await client.post(f"/api/v1/documents/{doc_id}/reprocess", headers=admin_hdr)
    assert reproc.status_code == 200 and reproc.json()["version"] == 2
    bad_retry = await client.post(f"/api/v1/documents/{doc_id}/retry", headers=admin_hdr)
    assert bad_retry.status_code == 400

    # 5. Query (hybrid) + verified citation + cross-workspace isolation
    qry = await client.post(
        f"/api/v1/workspaces/{hr_id}/queries",
        json={"question": "annual paid leave days", "mode": "hybrid"},
        headers=reader_hdr,
    )
    assert qry.status_code == 201
    qry_body = qry.json()
    query_id = qry_body["query_id"]
    assert "24 days" in qry_body["answer"]
    assert qry_body["citations"][0]["document_id"] == doc_id

    # Cross-workspace & outsider denied
    assert (
        await client.post(
            f"/api/v1/workspaces/{fin_id}/queries",
            json={"question": "annual paid leave", "mode": "hybrid"},
            headers=reader_hdr,
        )
    ).status_code == 403
    assert (
        await client.get(f"/api/v1/queries/{query_id}", headers=outsider_hdr)
    ).status_code == 403

    # Insufficient evidence in Finance workspace
    fin_qry = await client.post(
        f"/api/v1/workspaces/{fin_id}/queries",
        json={"question": "annual paid leave", "mode": "hybrid"},
        headers=admin_hdr,
    )
    assert fin_qry.status_code == 201 and fin_qry.json()["insufficient_evidence"] is True

    # 6. Evidence search, query history, get query, feedback
    search = await client.post(
        f"/api/v1/workspaces/{hr_id}/search",
        json={"query": "paid leave", "mode": "vector"},
        headers=reader_hdr,
    )
    assert search.status_code == 200 and len(search.json()) == 1

    history = await client.get(f"/api/v1/workspaces/{hr_id}/queries", headers=reader_hdr)
    assert history.status_code == 200 and len(history.json()) == 1
    assert (await client.get(f"/api/v1/queries/{query_id}", headers=reader_hdr)).status_code == 200

    fb = await client.post(
        f"/api/v1/queries/{query_id}/feedback",
        json={"rating": "up", "comment": "Accurate citation!"},
        headers=reader_hdr,
    )
    assert fb.status_code == 201 and fb.json()["rating"] == "up"

    # 7. Workspace analytics reflects live counts
    analytics = await client.get(f"/api/v1/workspaces/{hr_id}/analytics", headers=reader_hdr)
    assert analytics.status_code == 200
    a = analytics.json()
    assert a["total_documents"] == 1
    assert a["total_queries"] == 1
    assert a["feedback_up"] == 1

    # 8. Delete document (reader denied 403; admin succeeds & cleans index)
    assert (
        await client.delete(f"/api/v1/documents/{doc_id}", headers=reader_hdr)
    ).status_code == 403
    deleted = await client.delete(f"/api/v1/documents/{doc_id}", headers=admin_hdr)
    assert deleted.status_code == 200 and deleted.json()["status"] == "deleted"
    after_del = await client.post(
        f"/api/v1/workspaces/{hr_id}/queries",
        json={"question": "annual paid leave", "mode": "hybrid"},
        headers=reader_hdr,
    )
    assert after_del.json()["insufficient_evidence"] is True
