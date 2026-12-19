import asyncio
from typing import Any, Dict, List, Optional, Tuple

from fastapi import HTTPException, status
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_groq import ChatGroq

from app.core.config import get_settings
from app.core.logging import get_logger
from app.schemas.chat import SourceReference
from app.services.vector_store_service import VectorStoreService

logger = get_logger(__name__)

SYSTEM_PROMPT = """You are DocIQ, a precise and reliable document intelligence assistant.
Answer the user's question strictly based on the provided document excerpts below.

Rules:
1. Only state facts that are directly supported by the provided excerpts.
2. Do NOT invent, extrapolate, or use outside knowledge not present in the excerpts.
3. If the provided excerpts do not contain enough information to answer the question, clearly state: "I could not find sufficient information in the selected documents to answer this question."
4. Cite the source document name and page number inline when referencing information (e.g., [report.pdf, Page 3]).
5. Format your response cleanly in Markdown.

Document Excerpts:
{context}
"""


class RAGService:
    """Executes retrieval-augmented generation using ChromaDB and Groq Llama 3."""

    def __init__(self, vector_store_service: Optional[VectorStoreService] = None) -> None:
        self.settings = get_settings()
        self.vector_store_service = vector_store_service or VectorStoreService()

    def _get_llm(self) -> ChatGroq:
        if not self.settings.GROQ_API_KEY:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="GROQ_API_KEY is not configured on the server.",
            )
        return ChatGroq(
            api_key=self.settings.GROQ_API_KEY,
            model=self.settings.GROQ_MODEL,
            temperature=0.1,
            max_tokens=1536,
        )

    async def generate_answer(
        self,
        question: str,
        user_id: str,
        document_ids: Optional[List[str]] = None,
        chat_history: Optional[List[Dict[str, Any]]] = None,
    ) -> Tuple[str, List[SourceReference]]:
        """Retrieve relevant document chunks and generate a grounded answer."""
        results = await asyncio.to_thread(
            self.vector_store_service.similarity_search_with_score,
            question,
            user_id,
            document_ids if document_ids else None,
            self.settings.RETRIEVAL_TOP_K,
        )

        if not results:
            return (
                "I could not find any relevant information in your selected documents to answer this question.",
                [],
            )

        context_blocks: List[str] = []
        sources: List[SourceReference] = []
        seen_keys = set()

        for doc, score in results:
            meta = doc.metadata or {}
            doc_id = str(meta.get("document_id", ""))
            filename = str(meta.get("filename", "Unknown Document"))
            page = int(meta.get("page", 1))
            snippet = (doc.page_content or "").strip()

            context_blocks.append(
                f"[Source: {filename}, Page {page}]\n{snippet}"
            )

            dedup_key = (doc_id, page, snippet[:80])
            if dedup_key not in seen_keys:
                seen_keys.add(dedup_key)
                sources.append(
                    SourceReference(
                        document_id=doc_id,
                        filename=filename,
                        page=page,
                        snippet=snippet[:350] + ("..." if len(snippet) > 350 else ""),
                        score=round(float(score), 4),
                    )
                )

        context_text = "\n\n---\n\n".join(context_blocks)
        messages: List[BaseMessage] = [
            SystemMessage(content=SYSTEM_PROMPT.format(context=context_text))
        ]

        if chat_history:
            for msg in chat_history[-6:]:
                role = msg.get("role")
                content = msg.get("content", "")
                if role == "user":
                    messages.append(HumanMessage(content=content))
                elif role == "assistant":
                    messages.append(AIMessage(content=content))

        messages.append(HumanMessage(content=question))

        llm = self._get_llm()
        try:
            response = await llm.ainvoke(messages)
            answer = str(response.content).strip()
        except HTTPException:
            raise
        except Exception as exc:
            logger.exception("Groq LLM invocation failed")
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to generate response from AI model: {exc}",
            ) from exc

        return answer, sources
