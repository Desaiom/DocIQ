from typing import Optional

import chromadb
from chromadb.config import Settings as ChromaSettings

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)

_chroma_client: Optional[chromadb.ClientAPI] = None


def get_chroma_client() -> chromadb.ClientAPI:
    """Return a singleton persistent ChromaDB client."""
    global _chroma_client
    if _chroma_client is None:
        settings = get_settings()
        persist_dir = str(settings.chroma_path)
        logger.info("Initializing ChromaDB PersistentClient at %s", persist_dir)
        _chroma_client = chromadb.PersistentClient(
            path=persist_dir,
            settings=ChromaSettings(anonymized_telemetry=False),
        )
    return _chroma_client


def reset_chroma_client() -> None:
    """Reset the cached ChromaDB client (useful in tests)."""
    global _chroma_client
    _chroma_client = None
