"""Phase 1 multi-tenant & workspace RBAC isolation tests + audit verification."""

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


async def test_cross_tenant_and_cross_workspace_rbac_isolation(client: AsyncClient) -> None:
    admin_tok, _ = await _register(client, "admin@acme.com", "Acme Admin")
    hr_tok, hr_uid = await _register(client, "hr@acme.com", "HR Reader")
    outsider_tok, _ = await _register(client, "bob@other.com", "Other Org")

    admin_hdr = {"Authorization": f"Bearer {admin_tok}"}
    hr_hdr = {"Authorization": f"Bearer {hr_tok}"}
    outsider_hdr = {"Authorization": f"Bearer {outsider_tok}"}

    # Admin creates tenant + HR & Finance workspaces
    ten = await client.post("/api/v1/tenants", json={"name": "Acme Corp"}, headers=admin_hdr)
    assert ten.status_code == 201
    tenant_id = ten.json()["tenant_id"]

    hr_ws = await client.post(
        f"/api/v1/tenants/{tenant_id}/workspaces",
        json={"name": "HR", "category": "hr"},
        headers=admin_hdr,
    )
    fin_ws = await client.post(
        f"/api/v1/tenants/{tenant_id}/workspaces",
        json={"name": "Finance", "category": "finance"},
        headers=admin_hdr,
    )
    assert hr_ws.status_code == 201 and fin_ws.status_code == 201
    hr_id, fin_id = hr_ws.json()["workspace_id"], fin_ws.json()["workspace_id"]

    # Add HR user only to HR workspace as reader
    add = await client.post(
        f"/api/v1/workspaces/{hr_id}/members",
        json={"email": "hr@acme.com", "role": "reader"},
        headers=admin_hdr,
    )
    assert add.status_code == 201

    # HR user sees ONLY HR workspace, is DENIED Finance (403)
    hr_list = await client.get(f"/api/v1/tenants/{tenant_id}/workspaces", headers=hr_hdr)
    assert hr_list.status_code == 200
    assert [w["workspace_id"] for w in hr_list.json()] == [hr_id]

    assert (await client.get(f"/api/v1/workspaces/{hr_id}", headers=hr_hdr)).status_code == 200
    denied_fin = await client.get(f"/api/v1/workspaces/{fin_id}", headers=hr_hdr)
    assert denied_fin.status_code == 403
    assert denied_fin.json()["error"]["code"] == "ACCESS_DENIED"

    # Outsider from another org is DENIED Acme tenant & workspaces
    assert (
        await client.get(f"/api/v1/tenants/{tenant_id}", headers=outsider_hdr)
    ).status_code == 403
    assert (
        await client.get(f"/api/v1/workspaces/{hr_id}", headers=outsider_hdr)
    ).status_code == 403

    # HR reader cannot view audit events or remove members
    assert (
        await client.get(f"/api/v1/tenants/{tenant_id}/audit-events", headers=hr_hdr)
    ).status_code == 403
    assert (
        await client.delete(f"/api/v1/workspaces/{hr_id}/members/{hr_uid}", headers=hr_hdr)
    ).status_code == 403

    # Tenant admin sees complete audit trail with trace IDs
    audit = await client.get(f"/api/v1/tenants/{tenant_id}/audit-events", headers=admin_hdr)
    assert audit.status_code == 200
    actions = {e["action"] for e in audit.json()}
    assert {"tenant.created", "workspace.created", "workspace.member_added"}.issubset(actions)
    assert all(e["trace_id"].startswith("req_") for e in audit.json())
