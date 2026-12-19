from typing import Any, Dict, List, Optional, Tuple

from langchain_chroma import Chroma
from langchain_core.documents import Document

from app.core.config import get_settings
from app.core.logging import get_logger
from app.db.chroma import get_chroma_client
from app.services.embedding_service import get_embedding_model

logger = get_logger(__name__)


class VectorStoreService:
    """Manages persistent ChromaDB vector storage with user and document isolation."""

    def __init__(self) -> None:
        settings = get_settings()
        self.collection_name = settings.CHROMA_COLLECTION_NAME
        self.vector_store = Chroma(
            client=get_chroma_client(),
            collection_name=self.collection_name,
            embedding_function=get_embedding_model(),
        )

    def add_documents(
        self,
        chunks: List[Document],
        document_id: str,
    ) -> List[str]:
        """Persist document chunks and embeddings into ChromaDB."""
        if not chunks:
            return []
        ids = [f"{document_id}_chunk_{i}" for i in range(len(chunks))]
        self.vector_store.add_documents(documents=chunks, ids=ids)
        logger.info("Stored %d vectors in ChromaDB for document_id=%s", len(ids), document_id)
        return ids

    def similarity_search_with_score(
        self,
        query: str,
        user_id: str,
        document_ids: Optional[List[str]] = None,
        k: Optional[int] = None,
    ) -> List[Tuple[Document, float]]:
        """Retrieve relevant chunks strictly scoped to the authenticated user."""
        settings = get_settings()
        top_k = k or settings.RETRIEVAL_TOP_K

        if document_ids:
            where_filter: Dict[str, Any] = {
                "$and": [
                    {"user_id": {"$eq": user_id}},
                    {"document_id": {"$in": document_ids}},
                ]
            }
        else:
            where_filter = {"user_id": {"$eq": user_id}}

        return self.vector_store.similarity_search_with_score(
            query=query,
            k=top_k,
            filter=where_filter,
        )

    def delete_document_vectors(self, document_id: str, user_id: str) -> None:
        """Delete all vectors belonging to a specific document and user."""
        collection = self.vector_store._collection
        collection.delete(
            where={
                "$and": [
                    {"document_id": {"$eq": document_id}},
                    {"user_id": {"$eq": user_id}},
                ]
            }
        )
        logger.info(
            "Deleted ChromaDB vectors for document_id=%s user_id=%s",
            document_id,
            user_id,
        )
