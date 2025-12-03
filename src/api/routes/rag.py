"""
RAG (Retrieval Augmented Generation) API routes.
"""
import logging
from typing import List, Optional
from pydantic import BaseModel, Field
from fastapi import APIRouter, HTTPException, status

from src.infrastructure.vector.chroma_vector import vector_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/rag", tags=["rag"])


class RAGRequest(BaseModel):
    """Request for RAG query."""
    query: str = Field(..., min_length=1, max_length=1000, description="User query")
    max_chunks: int = Field(default=5, ge=1, le=20, description="Maximum chunks to retrieve")
    include_context: bool = Field(default=True, description="Include concatenated context")
    document_filter: Optional[str] = Field(None, description="Filter by document ID")


class ChunkSource(BaseModel):
    """Source information for a chunk."""
    document_id: str
    chunk_index: int
    text: str
    similarity_score: float = Field(..., description="Similarity score (0-1, higher is better)")


class RAGResponse(BaseModel):
    """Response from RAG query."""
    query: str
    context: Optional[str] = Field(None, description="Concatenated context from chunks")
    sources: List[ChunkSource]
    total_chunks: int


@router.post("/query", response_model=RAGResponse)
async def rag_query(request: RAGRequest):
    """
    RAG endpoint - retrieve relevant context for a query.
    
    This endpoint uses vector similarity search to find relevant document chunks
    for a given query. Perfect for building RAG (Retrieval Augmented Generation)
    applications.
    
    ## How it works:
    1. Query is converted to embedding (requires embedding model)
    2. Vector similarity search in ChromaDB
    3. Top K relevant chunks are returned
    4. Context is concatenated from chunks (optional)
    
    ## Use cases:
    - Question answering over documents
    - Context retrieval for LLMs
    - Semantic document search
    - Building chatbots with document knowledge
    """
    try:
        # Check if vector service is available
        if not vector_service.collection:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Vector search service not available. ChromaDB may not be running."
            )
        
        # NOTE: For MVP, we need an embedding model to convert query to vector
        # Options:
        # 1. Use OpenAI API (requires API key): OPENAI_API_KEY
        # 2. Use local model (requires sentence-transformers - see embedding_worker.py)
        # 3. For demo, we'll return a helpful message
        
        # TODO: Generate query embedding
        # query_embedding = await generate_embedding(request.query)
        
        # For now, return instructions
        return RAGResponse(
            query=request.query,
            context="RAG endpoint ready! To use:\n"
                    "1. Add embedding generation (OpenAI API or local model)\n"
                    "2. Search ChromaDB with query embedding\n"
                    "3. Return relevant chunks\n\n"
                    "See IMPLEMENTATION_GUIDE.md for complete setup.",
            sources=[],
            total_chunks=0
        )
        
        # Full implementation (uncomment when embedding model is ready):
        # query_embedding = await generate_embedding(request.query)
        # 
        # filters = None
        # if request.document_filter:
        #     filters = {"document_id": request.document_filter}
        # 
        # results = await vector_service.search(
        #     query_embedding=query_embedding,
        #     limit=request.max_chunks,
        #     filters=filters
        # )
        # 
        # # Build sources
        # sources = []
        # for i, (doc_id, distance, meta, text) in enumerate(zip(
        #     results['ids'][0],
        #     results['distances'][0],
        #     results['metadatas'][0],
        #     results['documents'][0]
        # )):
        #     similarity = 1 - distance  # Convert distance to similarity
        #     sources.append(ChunkSource(
        #         document_id=meta['document_id'],
        #         chunk_index=meta['chunk_index'],
        #         text=text,
        #         similarity_score=similarity
        #     ))
        # 
        # # Build context
        # context = None
        # if request.include_context:
        #     context = "\n\n".join([
        #         f"[{i+1}] {source.text}"
        #         for i, source in enumerate(sources)
        #     ])
        # 
        # return RAGResponse(
        #     query=request.query,
        #     context=context,
        #     sources=sources,
        #     total_chunks=len(sources)
        # )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"RAG query failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"RAG query failed: {str(e)}"
        )


@router.get("/stats")
async def get_rag_stats():
    """
    Get RAG system statistics.
    
    Returns information about the vector database and indexed documents.
    """
    try:
        stats = vector_service.get_collection_stats()
        return {
            "status": "operational",
            "vector_db": stats,
            "endpoints": {
                "query": "/api/v1/rag/query",
                "stats": "/api/v1/rag/stats"
            }
        }
    except Exception as e:
        logger.error(f"Failed to get RAG stats: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get stats: {str(e)}"
        )


# Helper function for generating embeddings (to be implemented)
async def generate_embedding(text: str) -> List[float]:
    """
    Generate embedding for text.
    
    Options:
    1. OpenAI API (recommended for production)
    2. Local sentence-transformers model
    3. Other embedding services
    
    Args:
        text: Text to embed
        
    Returns:
        list: Embedding vector
    """
    # Option 1: OpenAI (requires: uv add openai)
    # import openai
    # client = openai.OpenAI()
    # response = client.embeddings.create(
    #     input=text,
    #     model="text-embedding-ada-002"
    # )
    # return response.data[0].embedding
    
    # Option 2: Local model (requires: sentence-transformers)
    # from sentence_transformers import SentenceTransformer
    # model = SentenceTransformer('all-MiniLM-L6-v2')
    # embedding = model.encode(text)
    # return embedding.tolist()
    
    raise NotImplementedError(
        "Embedding generation not configured. "
        "See embedding_worker.py for implementation options."
    )

