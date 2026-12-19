from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, Field


class SourceReference(BaseModel):
    document_id: str
    filename: str
    page: int
    snippet: str
    score: Optional[float] = None


class ChatSessionCreate(BaseModel):
    title: Optional[str] = Field(default="New Chat", max_length=120)
    document_ids: List[str] = Field(default_factory=list)


class ChatSessionUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=120)
    document_ids: Optional[List[str]] = None


class ChatSessionResponse(BaseModel):
    id: str
    user_id: str
    title: str
    document_ids: List[str] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class ChatMessageCreate(BaseModel):
    content: str = Field(..., min_length=1, max_length=4000)
    document_ids: Optional[List[str]] = None


class ChatMessageResponse(BaseModel):
    id: str
    session_id: str
    role: Literal["user", "assistant"]
    content: str
    sources: List[SourceReference] = Field(default_factory=list)
    created_at: datetime


class ChatSessionDetailResponse(BaseModel):
    session: ChatSessionResponse
    messages: List[ChatMessageResponse]


class SendMessageResponse(BaseModel):
    user_message: ChatMessageResponse
    assistant_message: ChatMessageResponse
    session: ChatSessionResponse
