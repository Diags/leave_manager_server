"""
Database models for the MCP RAG Server.
"""
import enum
import uuid
from datetime import datetime
from sqlalchemy import Column, String, Integer, DateTime, Enum, JSON, BigInteger, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from src.infrastructure.database.base import Base


class DocumentStatus(str, enum.Enum):
    """Document processing status."""
    PENDING = "pending"
    PROCESSING = "processing"
    READY = "ready"
    ERROR = "error"


class Document(Base):
    """Document model for storing file metadata."""
    
    __tablename__ = "documents"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    filename = Column(String(255), nullable=False)
    mime_type = Column(String(100), nullable=False)
    size_bytes = Column(BigInteger, nullable=False, default=0)
    s3_key = Column(String(500), nullable=False, unique=True)
    status = Column(Enum(DocumentStatus), nullable=False, default=DocumentStatus.PENDING)
    user_id = Column(String(255), nullable=False, index=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    metadata_ = Column("metadata", JSON, nullable=True, default=dict)
    
    def __repr__(self) -> str:
        return f"<Document(id={self.id}, filename={self.filename}, status={self.status})>"


class DocumentContent(Base):
    """Extracted text content from documents."""
    
    __tablename__ = "document_content"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    document_id = Column(UUID(as_uuid=True), nullable=False, unique=True, index=True)
    raw_text = Column(String, nullable=False)  # TEXT type
    extracted_method = Column(String(50), nullable=False)  # 'pdf_pypdf', 'docx', 'ocr', etc.
    language = Column(String(10), nullable=True)  # 'en', 'fr', etc.
    char_count = Column(Integer, nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    
    def __repr__(self) -> str:
        return f"<DocumentContent(document_id={self.document_id}, method={self.extracted_method}, chars={self.char_count})>"


class DocumentChunk(Base):
    """Text chunks for embeddings and RAG."""
    
    __tablename__ = "document_chunks"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    document_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    chunk_index = Column(Integer, nullable=False)
    content = Column(String, nullable=False)  # TEXT type
    token_count = Column(Integer, nullable=False)
    start_pos = Column(Integer, nullable=True)
    end_pos = Column(Integer, nullable=True)
    metadata_ = Column("metadata", JSON, nullable=True, default=dict)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    
    def __repr__(self) -> str:
        return f"<DocumentChunk(document_id={self.document_id}, index={self.chunk_index}, tokens={self.token_count})>"
    
    __table_args__ = (
        # Ensure unique chunk index per document
        UniqueConstraint('document_id', 'chunk_index', name='uq_document_chunk'),
    )

