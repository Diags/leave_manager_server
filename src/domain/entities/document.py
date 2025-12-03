"""
Domain entities - Pure business objects without infrastructure dependencies.
"""
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional, Dict, Any
from uuid import UUID, uuid4


class DocumentStatus(str, Enum):
    """Document processing status."""
    PENDING = "pending"
    PROCESSING = "processing"
    READY = "ready"
    ERROR = "error"


@dataclass
class Document:
    """Document entity - core business object."""
    id: UUID
    filename: str
    mime_type: str
    size_bytes: int
    s3_key: str
    status: DocumentStatus
    user_id: str
    created_at: datetime
    updated_at: datetime
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    @staticmethod
    def create(
        filename: str,
        mime_type: str,
        size_bytes: int,
        user_id: str,
        s3_key: str
    ) -> "Document":
        """Factory method to create a new document."""
        now = datetime.utcnow()
        return Document(
            id=uuid4(),
            filename=filename,
            mime_type=mime_type,
            size_bytes=size_bytes,
            s3_key=s3_key,
            status=DocumentStatus.PENDING,
            user_id=user_id,
            created_at=now,
            updated_at=now,
            metadata={}
        )
    
    def mark_as_processing(self):
        """Mark document as being processed."""
        self.status = DocumentStatus.PROCESSING
        self.updated_at = datetime.utcnow()
    
    def mark_as_ready(self):
        """Mark document as ready."""
        self.status = DocumentStatus.READY
        self.updated_at = datetime.utcnow()
    
    def mark_as_error(self):
        """Mark document as having an error."""
        self.status = DocumentStatus.ERROR
        self.updated_at = datetime.utcnow()


@dataclass
class DocumentContent:
    """Extracted text content entity."""
    id: UUID
    document_id: UUID
    raw_text: str
    extracted_method: str
    language: Optional[str]
    char_count: int
    created_at: datetime
    
    @staticmethod
    def create(
        document_id: UUID,
        raw_text: str,
        extracted_method: str,
        language: Optional[str] = None
    ) -> "DocumentContent":
        """Factory method to create document content."""
        return DocumentContent(
            id=uuid4(),
            document_id=document_id,
            raw_text=raw_text,
            extracted_method=extracted_method,
            language=language,
            char_count=len(raw_text),
            created_at=datetime.utcnow()
        )


@dataclass
class DocumentChunk:
    """Document chunk entity for RAG."""
    id: UUID
    document_id: UUID
    chunk_index: int
    content: str
    token_count: int
    start_pos: Optional[int]
    end_pos: Optional[int]
    metadata: Dict[str, Any]
    created_at: datetime
    
    @staticmethod
    def create(
        document_id: UUID,
        chunk_index: int,
        content: str,
        token_count: int,
        start_pos: Optional[int] = None,
        end_pos: Optional[int] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> "DocumentChunk":
        """Factory method to create a document chunk."""
        return DocumentChunk(
            id=uuid4(),
            document_id=document_id,
            chunk_index=chunk_index,
            content=content,
            token_count=token_count,
            start_pos=start_pos,
            end_pos=end_pos,
            metadata=metadata or {},
            created_at=datetime.utcnow()
        )

