import asyncio
from pathlib import Path
from typing import Any, Dict, List

from bson import ObjectId
from fastapi import HTTPException, UploadFile, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.config import get_settings
from app.core.logging import get_logger
from app.models.common import serialize_doc, utc_now
from app.schemas.document import DocumentListResponse, DocumentResponse, DocumentStatus
from app.services.pdf_processor import PDFProcessor
from app.services.vector_store_service import VectorStoreService
from app.utils.file_utils import (
    build_safe_storage_path,
    compute_sha256,
    is_valid_pdf_bytes,
    sanitize_filename,
)

logger = get_logger(__name__)


class DocumentService:
    """Manages PDF uploads, processing, retrieval, and deletion."""

    def __init__(
        self,
        db: AsyncIOMotorDatabase,
        pdf_processor: PDFProcessor | None = None,
        vector_store_service: VectorStoreService | None = None,
    ) -> None:
        self.collection = db["documents"]
        self.pdf_processor = pdf_processor or PDFProcessor()
        self.vector_store_service = vector_store_service or VectorStoreService()
        self.settings = get_settings()

    async def upload_document(self, file: UploadFile, user_id: str) -> DocumentResponse:
        if not file.filename or not file.filename.lower().endswith(".pdf"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only PDF files (.pdf) are supported.",
            )

        content = await file.read()
        if not content:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded file is empty.",
            )

        if len(content) > self.settings.max_upload_size_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"File exceeds maximum allowed size of {self.settings.MAX_UPLOAD_SIZE_MB} MB.",
            )

        if not is_valid_pdf_bytes(content):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid PDF file format.",
            )

        file_hash = compute_sha256(content)
        duplicate = await self.collection.find_one(
            {"user_id": user_id, "file_hash": file_hash}
        )
        if duplicate:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Duplicate document: '{duplicate['filename']}' has already been uploaded.",
            )

        safe_name = sanitize_filename(file.filename)
        storage_path = build_safe_storage_path(
            self.settings.upload_path, user_id, safe_name
        )
        storage_path.write_bytes(content)

        now = utc_now()
        doc_record: Dict[str, Any] = {
            "user_id": user_id,
            "filename": safe_name,
            "file_path": str(storage_path),
            "file_size": len(content),
            "file_hash": file_hash,
            "page_count": 0,
            "chunk_count": 0,
            "status": DocumentStatus.PROCESSING.value,
            "error_message": None,
            "created_at": now,
            "updated_at": now,
        }
        insert_res = await self.collection.insert_one(doc_record)
        document_id = str(insert_res.inserted_id)

        try:
            chunks, page_count = await asyncio.to_thread(
                self.pdf_processor.process_pdf,
                storage_path,
                document_id,
                user_id,
                safe_name,
            )
            await asyncio.to_thread(
                self.vector_store_service.add_documents,
                chunks,
                document_id,
            )
            update_fields = {
                "status": DocumentStatus.COMPLETED.value,
                "page_count": page_count,
                "chunk_count": len(chunks),
                "error_message": None,
                "updated_at": utc_now(),
            }
        except Exception as exc:
            logger.exception("Failed processing document_id=%s", document_id)
            update_fields = {
                "status": DocumentStatus.FAILED.value,
                "error_message": str(exc),
                "updated_at": utc_now(),
            }

        await self.collection.update_one(
            {"_id": insert_res.inserted_id},
            {"$set": update_fields},
        )
        updated_doc = await self.collection.find_one({"_id": insert_res.inserted_id})
        return self._to_response(updated_doc)

    async def list_documents(self, user_id: str) -> DocumentListResponse:
        cursor = self.collection.find({"user_id": user_id}).sort("created_at", -1)
        docs = await cursor.to_list(length=500)
        items = [self._to_response(d) for d in docs]
        return DocumentListResponse(documents=items, total=len(items))

    async def get_document(self, document_id: str, user_id: str) -> DocumentResponse:
        doc = await self._get_owned_document(document_id, user_id)
        return self._to_response(doc)

    async def delete_document(self, document_id: str, user_id: str) -> None:
        doc = await self._get_owned_document(document_id, user_id)

        try:
            await asyncio.to_thread(
                self.vector_store_service.delete_document_vectors,
                document_id,
                user_id,
            )
        except Exception:
            logger.exception("Error deleting vectors for document_id=%s", document_id)

        file_path = doc.get("file_path")
        if file_path:
            path_obj = Path(file_path)
            if path_obj.exists() and path_obj.is_file():
                try:
                    path_obj.unlink()
                except OSError:
                    logger.warning("Could not delete local file %s", file_path)

        await self.collection.delete_one({"_id": doc["_id"], "user_id": user_id})

    async def validate_owned_documents(
        self, document_ids: List[str], user_id: str
    ) -> List[Dict[str, Any]]:
        """Verify all requested document IDs belong to the user and are Completed."""
        if not document_ids:
            return []

        object_ids = []
        for doc_id in document_ids:
            if not ObjectId.is_valid(doc_id):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid document ID: {doc_id}",
                )
            object_ids.append(ObjectId(doc_id))

        cursor = self.collection.find(
            {"_id": {"$in": object_ids}, "user_id": user_id}
        )
        found = await cursor.to_list(length=len(object_ids))
        if len(found) != len(set(document_ids)):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="One or more selected documents were not found.",
            )

        for doc in found:
            if doc.get("status") != DocumentStatus.COMPLETED.value:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Document '{doc.get('filename')}' is not ready (status: {doc.get('status')}).",
                )
        return found

    async def _get_owned_document(
        self, document_id: str, user_id: str
    ) -> Dict[str, Any]:
        if not ObjectId.is_valid(document_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid document ID format.",
            )
        doc = await self.collection.find_one(
            {"_id": ObjectId(document_id), "user_id": user_id}
        )
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found.",
            )
        return doc

    @staticmethod
    def _to_response(doc: Dict[str, Any]) -> DocumentResponse:
        s = serialize_doc(doc)
        return DocumentResponse(
            id=s["id"],
            user_id=s["user_id"],
            filename=s["filename"],
            file_size=s["file_size"],
            page_count=s.get("page_count", 0),
            chunk_count=s.get("chunk_count", 0),
            status=DocumentStatus(s["status"]),
            error_message=s.get("error_message"),
            created_at=s["created_at"],
            updated_at=s["updated_at"],
        )
