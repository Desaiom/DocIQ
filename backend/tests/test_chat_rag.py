from types import SimpleNamespace
from unittest.mock import AsyncMock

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
async def test_rag_chat_and_history_persistence(client, monkeypatch):
    token = await register_user(client, "Chat User", "chatuser@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    # Upload a PDF with real extractable content
    pdf_bytes = build_sample_pdf_bytes(
        "DocIQ stores embeddings in ChromaDB and metadata in MongoDB."
    )
    up_res = await client.post(
        "/api/v1/documents/upload",
        headers=headers,
        files={"file": ("system_overview.pdf", pdf_bytes, "application/pdf")},
    )
    assert up_res.status_code == 201
    doc_id = up_res.json()["id"]

    # Mock ChatGroq.ainvoke so we verify retrieval + prompt + persistence without live Groq key
    fake_llm = SimpleNamespace(
        ainvoke=AsyncMock(
            return_value=SimpleNamespace(
                content="DocIQ stores embeddings in ChromaDB and metadata in MongoDB [system_overview.pdf, Page 1]."
            )
        )
    )
    monkeypatch.setattr("app.services.rag_service.RAGService._get_llm", lambda self: fake_llm)

    # Create chat session scoped to the uploaded document
    sess_res = await client.post(
        "/api/v1/chat/sessions",
        headers=headers,
        json={"title": "New Chat", "document_ids": [doc_id]},
    )
    assert sess_res.status_code == 201
    session_id = sess_res.json()["id"]

    # Send a question
    msg_res = await client.post(
        f"/api/v1/chat/sessions/{session_id}/messages",
        headers=headers,
        json={"content": "Where does DocIQ store embeddings?"},
    )
    assert msg_res.status_code == 201
    payload = msg_res.json()
    assert payload["user_message"]["content"] == "Where does DocIQ store embeddings?"
    assert "ChromaDB" in payload["assistant_message"]["content"]
    assert len(payload["assistant_message"]["sources"]) >= 1
    assert payload["assistant_message"]["sources"][0]["filename"] == "system_overview.pdf"
    assert payload["assistant_message"]["sources"][0]["page"] == 1
    assert payload["session"]["title"] == "Where does DocIQ store embeddings?"

    # Verify chat history persists across requests
    detail_res = await client.get(
        f"/api/v1/chat/sessions/{session_id}",
        headers=headers,
    )
    assert detail_res.status_code == 200
    messages = detail_res.json()["messages"]
    assert len(messages) == 2
    assert messages[0]["role"] == "user"
    assert messages[1]["role"] == "assistant"

    # Another user cannot access this chat session
    other_token = await register_user(client, "Other User", "other@example.com")
    other_res = await client.get(
        f"/api/v1/chat/sessions/{session_id}",
        headers={"Authorization": f"Bearer {other_token}"},
    )
    assert other_res.status_code == 404

    # Delete session
    del_res = await client.delete(
        f"/api/v1/chat/sessions/{session_id}",
        headers=headers,
    )
    assert del_res.status_code == 204
