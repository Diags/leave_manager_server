"""
Pydantic schemas for document API requests and responses.
"""
from datetime import datetime
from typing import Optional, Any
from uuid import UUID
from pydantic import BaseModel, Field, ConfigDict
from src.infrastructure.database.models import DocumentStatus


class DocumentCreate(BaseModel):
    """Schema for creating a new document."""
    filename: str = Field(..., min_length=1, max_length=255, description="Original filename")
    mime_type: str = Field(..., max_length=100, description="MIME type of the document")
    size_bytes: int = Field(..., ge=0, description="File size in bytes")
    metadata: Optional[dict[str, Any]] = Field(default_factory=dict, description="Additional metadata")


class UploadURLResponse(BaseModel):
    """Response containing pre-signed upload URL."""
    document_id: UUID = Field(..., description="Unique document identifier")
    upload_url: str = Field(..., description="Pre-signed URL for uploading the file")
    s3_key: str = Field(..., description="S3 key where the file will be stored")
    expires_in: int = Field(default=3600, description="URL expiration time in seconds")


class DocumentResponse(BaseModel):
    """Schema for document response."""
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    filename: str
    mime_type: str
    size_bytes: int
    s3_key: str
    status: DocumentStatus
    user_id: str
    created_at: datetime
    updated_at: datetime
    metadata_: dict[str, Any] = Field(default_factory=dict, alias="metadata")
    download_url: Optional[str] = Field(None, description="Pre-signed download URL if requested")


class DocumentList(BaseModel):
    """Paginated list of documents."""
    items: list[DocumentResponse]
    total: int
    skip: int
    limit: int


class DocumentConfirm(BaseModel):
    """Schema for confirming successful upload."""
    success: bool = Field(..., description="Whether the upload was successful")


class SearchRequest(BaseModel):
    """Schema for search requests."""
    query: str = Field(..., min_length=1, max_length=500, description="Search query")
    limit: int = Field(default=10, ge=1, le=100, description="Maximum number of results")
    filters: Optional[dict[str, Any]] = Field(default=None, description="Additional filters")


class SearchResult(BaseModel):
    """Individual search result."""
    document_id: UUID
    filename: str
    score: float = Field(..., ge=0.0, le=1.0, description="Relevance score")
    snippet: Optional[str] = Field(None, description="Text snippet")
    metadata: dict[str, Any] = Field(default_factory=dict)


class SearchResponse(BaseModel):
    """Response for search requests."""
    results: list[SearchResult]
    total: int
    query: str

