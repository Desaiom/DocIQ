from typing import Any, Dict, List, Optional

from bson import ObjectId
from fastapi import HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.common import serialize_doc, utc_now
from app.schemas.chat import (
    ChatMessageCreate,
    ChatMessageResponse,
    ChatSessionCreate,
    ChatSessionDetailResponse,
    ChatSessionResponse,
    ChatSessionUpdate,
    SendMessageResponse,
    SourceReference,
)
from app.services.document_service import DocumentService
from app.services.rag_service import RAGService


class ChatService:
    """Manages persistent chat sessions, messages, and RAG orchestration."""

    def __init__(
        self,
        db: AsyncIOMotorDatabase,
        rag_service: Optional[RAGService] = None,
        document_service: Optional[DocumentService] = None,
    ) -> None:
        self.sessions = db["chat_sessions"]
        self.messages = db["chat_messages"]
        self.document_service = document_service or DocumentService(db)
        self.rag_service = rag_service or RAGService()

    async def create_session(
        self, payload: ChatSessionCreate, user_id: str
    ) -> ChatSessionResponse:
        if payload.document_ids:
            await self.document_service.validate_owned_documents(
                payload.document_ids, user_id
            )

        now = utc_now()
        title = (payload.title or "New Chat").strip() or "New Chat"
        doc: Dict[str, Any] = {
            "user_id": user_id,
            "title": title,
            "document_ids": list(dict.fromkeys(payload.document_ids)),
            "created_at": now,
            "updated_at": now,
        }
        result = await self.sessions.insert_one(doc)
        created = await self.sessions.find_one({"_id": result.inserted_id})
        return self._to_session_response(created)

    async def list_sessions(self, user_id: str) -> List[ChatSessionResponse]:
        cursor = self.sessions.find({"user_id": user_id}).sort("updated_at", -1)
        docs = await cursor.to_list(length=200)
        return [self._to_session_response(d) for d in docs]

    async def get_session_detail(
        self, session_id: str, user_id: str
    ) -> ChatSessionDetailResponse:
        session = await self._get_owned_session(session_id, user_id)
        cursor = self.messages.find({"session_id": session_id}).sort("created_at", 1)
        msg_docs = await cursor.to_list(length=1000)
        return ChatSessionDetailResponse(
            session=self._to_session_response(session),
            messages=[self._to_message_response(m) for m in msg_docs],
        )

    async def update_session(
        self, session_id: str, payload: ChatSessionUpdate, user_id: str
    ) -> ChatSessionResponse:
        session = await self._get_owned_session(session_id, user_id)
        updates: Dict[str, Any] = {"updated_at": utc_now()}

        if payload.title is not None:
            updates["title"] = payload.title.strip()
        if payload.document_ids is not None:
            if payload.document_ids:
                await self.document_service.validate_owned_documents(
                    payload.document_ids, user_id
                )
            updates["document_ids"] = list(dict.fromkeys(payload.document_ids))

        await self.sessions.update_one(
            {"_id": session["_id"], "user_id": user_id},
            {"$set": updates},
        )
        updated = await self.sessions.find_one({"_id": session["_id"]})
        return self._to_session_response(updated)

    async def delete_session(self, session_id: str, user_id: str) -> None:
        session = await self._get_owned_session(session_id, user_id)
        await self.messages.delete_many({"session_id": session_id})
        await self.sessions.delete_one({"_id": session["_id"], "user_id": user_id})

    async def send_message(
        self, session_id: str, payload: ChatMessageCreate, user_id: str
    ) -> SendMessageResponse:
        session = await self._get_owned_session(session_id, user_id)
        question = payload.content.strip()
        if not question:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Message content cannot be empty.",
            )

        # Determine active document scope (explicit override or session default)
        active_doc_ids = (
            list(dict.fromkeys(payload.document_ids))
            if payload.document_ids is not None
            else session.get("document_ids", [])
        )

        if active_doc_ids:
            await self.document_service.validate_owned_documents(
                active_doc_ids, user_id
            )
        else:
            # Ensure user has at least one completed document
            user_docs = await self.document_service.list_documents(user_id)
            completed_ids = [
                d.id for d in user_docs.documents if d.status.value == "Completed"
            ]
            if not completed_ids:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Please upload and process at least one PDF document before asking questions.",
                )
            active_doc_ids = completed_ids

        # Fetch prior messages for conversational context
        history_cursor = self.messages.find({"session_id": session_id}).sort(
            "created_at", 1
        )
        history_docs = await history_cursor.to_list(length=50)

        answer, sources = await self.rag_service.generate_answer(
            question=question,
            user_id=user_id,
            document_ids=active_doc_ids,
            chat_history=history_docs,
        )

        user_msg_time = utc_now()
        user_msg_doc: Dict[str, Any] = {
            "session_id": session_id,
            "user_id": user_id,
            "role": "user",
            "content": question,
            "sources": [],
            "created_at": user_msg_time,
        }
        user_insert = await self.messages.insert_one(user_msg_doc)
        user_msg_doc["_id"] = user_insert.inserted_id

        assistant_msg_time = utc_now()
        assistant_msg_doc: Dict[str, Any] = {
            "session_id": session_id,
            "user_id": user_id,
            "role": "assistant",
            "content": answer,
            "sources": [s.model_dump() for s in sources],
            "created_at": assistant_msg_time,
        }
        assistant_insert = await self.messages.insert_one(assistant_msg_doc)
        assistant_msg_doc["_id"] = assistant_insert.inserted_id

        session_updates: Dict[str, Any] = {"updated_at": assistant_msg_time}
        if payload.document_ids is not None:
            session_updates["document_ids"] = active_doc_ids
        if session.get("title") in ("New Chat", "") and not history_docs:
            session_updates["title"] = (
                question[:60] + ("..." if len(question) > 60 else "")
            )

        await self.sessions.update_one(
            {"_id": session["_id"]},
            {"$set": session_updates},
        )
        updated_session = await self.sessions.find_one({"_id": session["_id"]})

        return SendMessageResponse(
            user_message=self._to_message_response(user_msg_doc),
            assistant_message=self._to_message_response(assistant_msg_doc),
            session=self._to_session_response(updated_session),
        )

    async def _get_owned_session(
        self, session_id: str, user_id: str
    ) -> Dict[str, Any]:
        if not ObjectId.is_valid(session_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid chat session ID format.",
            )
        session = await self.sessions.find_one(
            {"_id": ObjectId(session_id), "user_id": user_id}
        )
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Chat session not found.",
            )
        return session

    @staticmethod
    def _to_session_response(doc: Dict[str, Any]) -> ChatSessionResponse:
        s = serialize_doc(doc)
        return ChatSessionResponse(
            id=s["id"],
            user_id=s["user_id"],
            title=s["title"],
            document_ids=s.get("document_ids", []),
            created_at=s["created_at"],
            updated_at=s["updated_at"],
        )

    @staticmethod
    def _to_message_response(doc: Dict[str, Any]) -> ChatMessageResponse:
        s = serialize_doc(doc)
        sources = [SourceReference(**src) for src in s.get("sources", [])]
        return ChatMessageResponse(
            id=s["id"],
            session_id=s["session_id"],
            role=s["role"],
            content=s["content"],
            sources=sources,
            created_at=s["created_at"],
        )
