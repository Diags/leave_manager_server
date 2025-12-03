"""
Document management API routes.
"""
import logging
from uuid import UUID
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from src.infrastructure.database.session import get_db
from src.api.dependencies import get_current_user
from src.schemas.document import (
    DocumentCreate,
    DocumentResponse,
    DocumentList,
    DocumentConfirm,
    UploadURLResponse
)
from src.application.document_service import document_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/documents", tags=["documents"])

# Constants
DOCUMENT_NOT_FOUND = "Document not found"


@router.post("", response_model=UploadURLResponse, status_code=status.HTTP_201_CREATED)
async def create_document(
    document_data: DocumentCreate,
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(get_current_user)
):
    """
    Create a new document and get a pre-signed upload URL.
    
    The client should use the returned upload_url to upload the file directly to MinIO.
    After successful upload, call the confirm endpoint.
    """
    try:
        document, upload_url = await document_service.create_document(
            db=db,
            document_data=document_data,
            user_id=current_user
        )
        
        return UploadURLResponse(
            document_id=document.id,
            upload_url=upload_url,
            s3_key=document.s3_key,
            expires_in=3600
        )
    except Exception as e:
        logger.error(f"Failed to create document: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create document"
        )


@router.post("/{document_id}/confirm", response_model=DocumentResponse)
async def confirm_document_upload(
    document_id: UUID,
    confirmation: DocumentConfirm,
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(get_current_user)
):
    """
    Confirm that a document was successfully uploaded to MinIO.
    
    This endpoint verifies the file exists in storage and updates the document status.
    """
    document = await document_service.confirm_upload(
        db=db,
        document_id=document_id,
        user_id=current_user
    )
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=DOCUMENT_NOT_FOUND
        )
    
    return document


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: UUID,
    include_download_url: bool = Query(default=True, description="Include pre-signed download URL"),
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(get_current_user)
):
    """
    Get a document by ID.
    
    Optionally includes a pre-signed download URL for accessing the file.
    """
    document = await document_service.get_document(
        db=db,
        document_id=document_id,
        user_id=current_user,
        include_download_url=include_download_url
    )
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=DOCUMENT_NOT_FOUND
        )
    
    return document


@router.get("", response_model=DocumentList)
async def list_documents(
    skip: int = Query(default=0, ge=0, description="Number of records to skip"),
    limit: int = Query(default=10, ge=1, le=100, description="Maximum number of records"),
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(get_current_user)
):
    """
    List documents for the current user with pagination.
    """
    documents, total = await document_service.list_documents(
        db=db,
        user_id=current_user,
        skip=skip,
        limit=limit
    )
    
    return DocumentList(
        items=documents,
        total=total,
        skip=skip,
        limit=limit
    )


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    document_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(get_current_user)
):
    """
    Delete a document (both metadata and file from storage).
    """
    success = await document_service.delete_document(
        db=db,
        document_id=document_id,
        user_id=current_user
    )
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    return None

