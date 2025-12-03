"""
Repository implementations using SQLAlchemy.
"""
from typing import List, Optional, Tuple
from uuid import UUID
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from src.domain.repositories.document_repository import (
    IDocumentRepository,
    IDocumentContentRepository,
    IDocumentChunkRepository
)
from src.domain.entities.document import Document as DomainDocument, DocumentStatus
from src.infrastructure.database.models import Document as DBDocument, DocumentContent as DBContent, DocumentChunk as DBChunk


class DocumentRepository(IDocumentRepository):
    """SQLAlchemy implementation of document repository."""
    
    def __init__(self, session: AsyncSession):
        self.session = session
    
    async def create(self, document: DomainDocument) -> DomainDocument:
        """Create a new document."""
        db_document = DBDocument(
            id=document.id,
            filename=document.filename,
            mime_type=document.mime_type,
            size_bytes=document.size_bytes,
            s3_key=document.s3_key,
            status=document.status,
            user_id=document.user_id,
            created_at=document.created_at,
            updated_at=document.updated_at,
            metadata_=document.metadata
        )
        self.session.add(db_document)
        await self.session.commit()
        await self.session.refresh(db_document)
        return self._to_domain(db_document)
    
    async def get_by_id(self, document_id: UUID, user_id: str) -> Optional[DomainDocument]:
        """Get document by ID."""
        result = await self.session.execute(
            select(DBDocument).where(
                DBDocument.id == document_id,
                DBDocument.user_id == user_id
            )
        )
        db_document = result.scalar_one_or_none()
        return self._to_domain(db_document) if db_document else None
    
    async def list_by_user(
        self, user_id: str, skip: int = 0, limit: int = 10
    ) -> Tuple[List[DomainDocument], int]:
        """List documents for a user."""
        # Get total count
        count_result = await self.session.execute(
            select(func.count()).select_from(DBDocument).where(
                DBDocument.user_id == user_id
            )
        )
        total = count_result.scalar()
        
        # Get documents
        result = await self.session.execute(
            select(DBDocument)
            .where(DBDocument.user_id == user_id)
            .order_by(DBDocument.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        db_documents = result.scalars().all()
        
        return [self._to_domain(doc) for doc in db_documents], total
    
    async def update(self, document: DomainDocument) -> DomainDocument:
        """Update a document."""
        result = await self.session.execute(
            select(DBDocument).where(DBDocument.id == document.id)
        )
        db_document = result.scalar_one()
        
        db_document.status = document.status
        db_document.updated_at = document.updated_at
        db_document.metadata_ = document.metadata
        
        await self.session.commit()
        await self.session.refresh(db_document)
        return self._to_domain(db_document)
    
    async def delete(self, document_id: UUID, user_id: str) -> bool:
        """Delete a document."""
        result = await self.session.execute(
            select(DBDocument).where(
                DBDocument.id == document_id,
                DBDocument.user_id == user_id
            )
        )
        db_document = result.scalar_one_or_none()
        
        if not db_document:
            return False
        
        await self.session.delete(db_document)
        await self.session.commit()
        return True
    
    async def search_by_filename(
        self, user_id: str, query: str, limit: int = 10
    ) -> List[DomainDocument]:
        """Search documents by filename."""
        result = await self.session.execute(
            select(DBDocument)
            .where(
                DBDocument.user_id == user_id,
                DBDocument.filename.ilike(f"%{query}%")
            )
            .limit(limit)
        )
        db_documents = result.scalars().all()
        return [self._to_domain(doc) for doc in db_documents]
    
    @staticmethod
    def _to_domain(db_document: DBDocument) -> DomainDocument:
        """Convert database model to domain entity."""
        return DomainDocument(
            id=db_document.id,
            filename=db_document.filename,
            mime_type=db_document.mime_type,
            size_bytes=db_document.size_bytes,
            s3_key=db_document.s3_key,
            status=DocumentStatus(db_document.status.value),
            user_id=db_document.user_id,
            created_at=db_document.created_at,
            updated_at=db_document.updated_at,
            metadata=db_document.metadata_ or {}
        )

