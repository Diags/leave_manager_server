"""
Repository interfaces (Ports) - Define contracts for data access.
"""
from abc import ABC, abstractmethod
from typing import List, Optional, Tuple
from uuid import UUID
from src.domain.entities.document import Document, DocumentContent, DocumentChunk


class IDocumentRepository(ABC):
    """Interface for document repository."""
    
    @abstractmethod
    async def create(self, document: Document) -> Document:
        """Create a new document."""
        pass
    
    @abstractmethod
    async def get_by_id(self, document_id: UUID, user_id: str) -> Optional[Document]:
        """Get document by ID."""
        pass
    
    @abstractmethod
    async def list_by_user(
        self, user_id: str, skip: int = 0, limit: int = 10
    ) -> Tuple[List[Document], int]:
        """List documents for a user with pagination."""
        pass
    
    @abstractmethod
    async def update(self, document: Document) -> Document:
        """Update a document."""
        pass
    
    @abstractmethod
    async def delete(self, document_id: UUID, user_id: str) -> bool:
        """Delete a document."""
        pass
    
    @abstractmethod
    async def search_by_filename(
        self, user_id: str, query: str, limit: int = 10
    ) -> List[Document]:
        """Search documents by filename."""
        pass


class IDocumentContentRepository(ABC):
    """Interface for document content repository."""
    
    @abstractmethod
    async def create(self, content: DocumentContent) -> DocumentContent:
        """Create document content."""
        pass
    
    @abstractmethod
    async def get_by_document_id(self, document_id: UUID) -> Optional[DocumentContent]:
        """Get content by document ID."""
        pass
    
    @abstractmethod
    async def delete(self, document_id: UUID) -> bool:
        """Delete document content."""
        pass


class IDocumentChunkRepository(ABC):
    """Interface for document chunk repository."""
    
    @abstractmethod
    async def create_many(self, chunks: List[DocumentChunk]) -> List[DocumentChunk]:
        """Create multiple chunks."""
        pass
    
    @abstractmethod
    async def get_by_document_id(self, document_id: UUID) -> List[DocumentChunk]:
        """Get all chunks for a document."""
        pass
    
    @abstractmethod
    async def delete_by_document_id(self, document_id: UUID) -> bool:
        """Delete all chunks for a document."""
        pass

