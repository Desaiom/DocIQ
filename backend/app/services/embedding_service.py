from functools import lru_cache

from langchain_huggingface import HuggingFaceEmbeddings

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


@lru_cache
def get_embedding_model() -> HuggingFaceEmbeddings:
    """Return a cached HuggingFaceEmbeddings instance."""
    settings = get_settings()
    logger.info("Loading HuggingFace embedding model: %s", settings.HUGGINGFACE_EMBEDDING_MODEL)
    return HuggingFaceEmbeddings(
        model_name=settings.HUGGINGFACE_EMBEDDING_MODEL,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )
