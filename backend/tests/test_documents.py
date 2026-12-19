import pytest

from tests.conftest import build_sample_pdf_bytes


async def register_user(client, name: str, email: str) -> str:
    res = await client.post(
        "/api/v1/auth/register",
        json={
            "full_name": name,
            "email": email,
            "password": "Password123!",
        },
    )
    assert res.status_code == 201
    return res.json()["access_token"]


@pytest.mark.asyncio
async def test_pdf_upload_validation_and_retrieval(client):
    token = await register_user(client, "Doc User", "docuser@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    # Reject non-PDF file
    bad_res = await client.post(
        "/api/v1/documents/upload",
        headers=headers,
        files={"file": ("notes.txt", b"plain text content", "text/plain")},
    )
    assert bad_res.status_code == 400

    # Reject spoofed .pdf extension with non-PDF bytes
    spoof_res = await client.post(
        "/api/v1/documents/upload",
        headers=headers,
        files={"file": ("fake.pdf", b"not actually a pdf", "application/pdf")},
    )
    assert spoof_res.status_code == 400

    # Valid PDF upload
    pdf_bytes = build_sample_pdf_bytes("DocIQ supports FastAPI and ChromaDB retrieval.")
    up_res = await client.post(
        "/api/v1/documents/upload",
        headers=headers,
        files={"file": ("architecture.pdf", pdf_bytes, "application/pdf")},
    )
    assert up_res.status_code == 201
    doc = up_res.json()
    assert doc["status"] == "Completed"
    assert doc["page_count"] == 1
    assert doc["chunk_count"] >= 1
    doc_id = doc["id"]

    # Duplicate upload rejected
    dup_res = await client.post(
        "/api/v1/documents/upload",
        headers=headers,
        files={"file": ("architecture.pdf", pdf_bytes, "application/pdf")},
    )
    assert dup_res.status_code == 409

    # List & Get document
    list_res = await client.get("/api/v1/documents/", headers=headers)
    assert list_res.status_code == 200
    assert list_res.json()["total"] == 1

    get_res = await client.get(f"/api/v1/documents/{doc_id}", headers=headers)
    assert get_res.status_code == 200
    assert get_res.json()["filename"] == "architecture.pdf"

    # Delete document
    del_res = await client.delete(f"/api/v1/documents/{doc_id}", headers=headers)
    assert del_res.status_code == 204

    list_after = await client.get("/api/v1/documents/", headers=headers)
    assert list_after.json()["total"] == 0


@pytest.mark.asyncio
async def test_user_level_document_isolation(client):
    token_a = await register_user(client, "User A", "usera@example.com")
    token_b = await register_user(client, "User B", "userb@example.com")

    pdf_bytes = build_sample_pdf_bytes("Confidential document belonging to User A.")
    up_res = await client.post(
        "/api/v1/documents/upload",
        headers={"Authorization": f"Bearer {token_a}"},
        files={"file": ("secret_a.pdf", pdf_bytes, "application/pdf")},
    )
    assert up_res.status_code == 201
    doc_id = up_res.json()["id"]

    # User B cannot see, fetch, or delete User A's document
    list_b = await client.get(
        "/api/v1/documents/",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert list_b.status_code == 200
    assert list_b.json()["total"] == 0

    get_b = await client.get(
        f"/api/v1/documents/{doc_id}",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert get_b.status_code == 404

    del_b = await client.delete(
        f"/api/v1/documents/{doc_id}",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert del_b.status_code == 404
