from datetime import datetime
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel


class DocumentStatus(str, Enum):
    PROCESSING = "Processing"
    COMPLETED = "Completed"
    FAILED = "Failed"


class DocumentResponse(BaseModel):
    id: str
    user_id: str
    filename: str
    file_size: int
    page_count: int = 0
    chunk_count: int = 0
    status: DocumentStatus
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class DocumentListResponse(BaseModel):
    documents: List[DocumentResponse]
    total: int
