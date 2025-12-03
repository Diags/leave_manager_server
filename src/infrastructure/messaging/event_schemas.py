"""
Event schemas for Kafka messages.
"""
from datetime import datetime
from typing import Optional, Any
from uuid import UUID
from pydantic import BaseModel, Field


class BaseEvent(BaseModel):
    """Base event schema with common fields."""
    event_id: str = Field(default_factory=lambda: str(UUID))
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    event_type: str


class DocumentUploadedEvent(BaseEvent):
    """Event published when a document is uploaded to MinIO."""
    event_type: str = "document.uploaded"
    document_id: UUID
    s3_key: str
    filename: str
    mime_type: str
    size_bytes: int
    user_id: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class TextExtractedEvent(BaseEvent):
    """Event published when text is extracted from a document."""
    event_type: str = "text.extracted"
    document_id: UUID
    extraction_method: str  # "direct", "ocr"
    char_count: int
    language: Optional[str] = None
    success: bool = True
    error: Optional[str] = None


class OCRCompletedEvent(BaseEvent):
    """Event published when OCR processing is completed."""
    event_type: str = "ocr.completed"
    document_id: UUID
    pages_processed: int
    char_count: int
    confidence: Optional[float] = None
    success: bool = True
    error: Optional[str] = None


class ChunksCreatedEvent(BaseEvent):
    """Event published when document chunks are created."""
    event_type: str = "chunks.created"
    document_id: UUID
    chunk_count: int
    total_tokens: int
    chunking_strategy: str = "recursive"
    success: bool = True
    error: Optional[str] = None


class EmbeddingsCreatedEvent(BaseEvent):
    """Event published when embeddings are generated."""
    event_type: str = "embeddings.created"
    document_id: UUID
    chunk_count: int
    embedding_model: str
    vector_dimension: int
    success: bool = True
    error: Optional[str] = None


class DocumentProcessedEvent(BaseEvent):
    """Event published when document processing is complete."""
    event_type: str = "document.processed"
    document_id: UUID
    status: str  # "ready", "error"
    processing_time_seconds: float
    steps_completed: list[str]
    error: Optional[str] = None


class DocumentErrorEvent(BaseEvent):
    """Event published when document processing fails."""
    event_type: str = "document.error"
    document_id: UUID
    error_message: str
    error_type: str
    step_failed: str
    retry_count: int = 0

