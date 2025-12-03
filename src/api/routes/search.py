"""
Search API routes (RAG-ready).
"""
import logging
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from src.infrastructure.database.session import get_db
from src.api.dependencies import get_current_user
from src.schemas.document import SearchRequest, SearchResponse, SearchResult
from src.application.document_service import document_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/search", tags=["search"])


@router.post("", response_model=SearchResponse)
async def search_documents(
    search_request: SearchRequest,
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(get_current_user)
):
    """
    Search documents using semantic search.
    
    Currently implements simple filename search.
    TODO: Integrate with ChromaDB for vector-based semantic search.
    """
    try:
        # Simple search for MVP
        documents = await document_service.search_documents(
            db=db,
            user_id=current_user,
            query=search_request.query,
            limit=search_request.limit
        )
        
        # Convert to search results
        results = [
            SearchResult(
                document_id=doc.id,
                filename=doc.filename,
                score=1.0,  # Placeholder score
                snippet=None,  # TODO: Add text snippets when we have content extraction
                metadata=doc.metadata_ or {}
            )
            for doc in documents
        ]
        
        return SearchResponse(
            results=results,
            total=len(results),
            query=search_request.query
        )
        
    except Exception as e:
        logger.error(f"Search failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Search failed"
        )

