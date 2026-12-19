from typing import Any, Dict

from fastapi import APIRouter, Depends, File, Response, UploadFile, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.security import get_current_user
from app.db.mongodb import get_database
from app.schemas.document import DocumentListResponse, DocumentResponse
from app.services.document_service import DocumentService

router = APIRouter()


@router.post(
    "/upload",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload and index a PDF document",
)
async def upload_document(
    file: UploadFile = File(...),
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
) -> DocumentResponse:
    service = DocumentService(db)
    return await service.upload_document(file=file, user_id=str(current_user["_id"]))


@router.get(
    "/",
    response_model=DocumentListResponse,
    status_code=status.HTTP_200_OK,
    summary="List all documents uploaded by the current user",
)
async def list_documents(
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
) -> DocumentListResponse:
    service = DocumentService(db)
    return await service.list_documents(user_id=str(current_user["_id"]))


@router.get(
    "/{document_id}",
    response_model=DocumentResponse,
    status_code=status.HTTP_200_OK,
    summary="Get details for a specific document",
)
async def get_document(
    document_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
) -> DocumentResponse:
    service = DocumentService(db)
    return await service.get_document(
        document_id=document_id, user_id=str(current_user["_id"])
    )


@router.delete(
    "/{document_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a document and its vector embeddings",
)
async def delete_document(
    document_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
) -> Response:
    service = DocumentService(db)
    await service.delete_document(
        document_id=document_id, user_id=str(current_user["_id"])
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
