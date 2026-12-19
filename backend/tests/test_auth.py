import pytest


@pytest.mark.asyncio
async def test_register_login_and_me(client):
    # Register
    reg_res = await client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Alice Tester",
            "email": "alice@example.com",
            "password": "SecurePassword123",
        },
    )
    assert reg_res.status_code == 201
    reg_data = reg_res.json()
    assert "access_token" in reg_data
    assert reg_data["user"]["email"] == "alice@example.com"

    # Duplicate email rejected
    dup_res = await client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Alice Two",
            "email": "alice@example.com",
            "password": "SecurePassword123",
        },
    )
    assert dup_res.status_code == 409

    # Login
    login_res = await client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": "SecurePassword123"},
    )
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]

    # Current user
    me_res = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me_res.status_code == 200
    assert me_res.json()["full_name"] == "Alice Tester"


@pytest.mark.asyncio
async def test_unauthorized_access_rejected(client):
    res_me = await client.get("/api/v1/auth/me")
    assert res_me.status_code == 401

    res_docs = await client.get("/api/v1/documents/")
    assert res_docs.status_code == 401

    res_chat = await client.get("/api/v1/chat/sessions")
    assert res_chat.status_code == 401

    res_bad_token = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer invalid.jwt.token"},
    )
    assert res_bad_token.status_code == 401
