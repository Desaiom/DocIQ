import hashlib
from typing import List

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from langchain_core.embeddings import Embeddings
from mongomock_motor import AsyncMongoMockClient

from app.core.config import get_settings
from app.db.chroma import reset_chroma_client
from app.db.mongodb import ensure_indexes, get_database
from app.main import app


class DeterministicTestEmbeddings(Embeddings):
    """Lightweight deterministic embeddings for fast offline integration tests."""

    def _embed(self, text: str) -> List[float]:
        digest = hashlib.sha256(text.encode("utf-8")).digest()
        return [b / 255.0 for b in digest]

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        return [self._embed(t) for t in texts]

    def embed_query(self, text: str) -> List[float]:
        return self._embed(text)


def build_sample_pdf_bytes(text: str = "DocIQ uses FastAPI, MongoDB, and ChromaDB.") -> bytes:
    """Create a valid minimal single-page PDF containing extractable ASCII text."""
    escaped = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    stream = f"BT /F1 12 Tf 72 720 Td ({escaped}) Tj ET".encode("latin-1")

    objects = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        (
            b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            b"/Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>\nendobj\n"
        ),
        (
            f"4 0 obj\n<< /Length {len(stream)} >>\nstream\n".encode("latin-1")
            + stream
            + b"\nendstream\nendobj\n"
        ),
        b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
    ]

    pdf = bytearray(b"%PDF-1.4\n")
    offsets = []
    for obj in objects:
        offsets.append(len(pdf))
        pdf.extend(obj)

    xref_pos = len(pdf)
    pdf.extend(f"xref\n0 {len(objects) + 1}\n".encode("latin-1"))
    pdf.extend(b"0000000000 65535 f \n")
    for off in offsets:
        pdf.extend(f"{off:010d} 00000 n \n".encode("latin-1"))

    pdf.extend(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode(
            "latin-1"
        )
    )
    return bytes(pdf)


@pytest_asyncio.fixture
async def test_env(tmp_path, monkeypatch):
    """Provide isolated MongoDB, ChromaDB, upload storage, and deterministic embeddings."""
    upload_dir = tmp_path / "uploads"
    chroma_dir = tmp_path / "chroma_db"
    upload_dir.mkdir(parents=True, exist_ok=True)
    chroma_dir.mkdir(parents=True, exist_ok=True)

    monkeypatch.setenv("UPLOAD_DIRECTORY", str(upload_dir))
    monkeypatch.setenv("CHROMA_PERSIST_DIRECTORY", str(chroma_dir))
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-at-least-32-bytes-long")
    monkeypatch.setenv("GROQ_API_KEY", "test-groq-key")

    get_settings.cache_clear()
    reset_chroma_client()

    # Patch embedding model so tests run offline without downloading HuggingFace weights
    import app.services.embedding_service as emb_mod
    import app.services.vector_store_service as vs_mod

    fake_embeddings = DeterministicTestEmbeddings()
    monkeypatch.setattr(emb_mod, "get_embedding_model", lambda: fake_embeddings)
    monkeypatch.setattr(vs_mod, "get_embedding_model", lambda: fake_embeddings)

    mongo_client = AsyncMongoMockClient()
    db = mongo_client["dociq_test"]
    await ensure_indexes(db)

    app.dependency_overrides[get_database] = lambda: db

    yield db

    app.dependency_overrides.clear()
    reset_chroma_client()
    get_settings.cache_clear()


@pytest_asyncio.fixture
async def client(test_env):
    """Async HTTP test client bound to the FastAPI application."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
