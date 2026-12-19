"""Phase 1 JWT + bcrypt authentication tests."""

from __future__ import annotations

from httpx import AsyncClient


async def test_register_login_me_and_invalid_credentials(client: AsyncClient) -> None:
    reg = await client.post(
        "/api/v1/auth/register",
        json={"email": "alice@acme.com", "password": "StrongPassword123!", "full_name": "Alice"},
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    assert token

    dup = await client.post(
        "/api/v1/auth/register",
        json={"email": "alice@acme.com", "password": "StrongPassword123!"},
    )
    assert dup.status_code == 409
    assert dup.json()["error"]["code"] == "RESOURCE_CONFLICT"

    bad = await client.post(
        "/api/v1/auth/login",
        json={"email": "alice@acme.com", "password": "wrong-password"},
    )
    assert bad.status_code == 401

    login = await client.post(
        "/api/v1/auth/login",
        json={"email": "alice@acme.com", "password": "StrongPassword123!"},
    )
    assert login.status_code == 200

    me = await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "alice@acme.com"

    unauth = await client.get("/api/v1/auth/me")
    assert unauth.status_code == 401
