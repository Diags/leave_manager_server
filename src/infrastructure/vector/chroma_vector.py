"""
Vector database service for semantic search using ChromaDB.
"""
import logging
from typing import List, Dict, Any, Optional
import chromadb
from chromadb.config import Settings as ChromaSettings

logger = logging.getLogger(__name__)


class VectorService:
    """Service for managing vector embeddings in ChromaDB."""
    
    def __init__(
        self,
        host: str = "localhost",
        port: int = 8001,
        collection_name: str = "documents"
    ):
        """
        Initialize the vector service.
        
        Args:
            host: ChromaDB host
            port: ChromaDB port
            collection_name: Name of the collection to use
        """
        self.host = host
        self.port = port
        self.collection_name = collection_name
        self.client = None
        self.collection = None
        
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize ChromaDB client and collection."""
        try:
            self.client = chromadb.HttpClient(
                host=self.host,
                port=self.port,
                settings=ChromaSettings(
                    anonymized_telemetry=False,
                    allow_reset=True
                )
            )
            
            # Get or create collection
            self.collection = self.client.get_or_create_collection(
                name=self.collection_name,
                metadata={
                    "hnsw:space": "cosine",  # Use cosine similarity
                    "description": "Document embeddings for RAG"
                }
            )
            
            logger.info(f"ChromaDB collection '{self.collection_name}' initialized")
            logger.info(f"Connected to ChromaDB at {self.host}:{self.port}")
            
        except Exception as e:
            logger.error(f"Failed to initialize ChromaDB: {e}")
            logger.warning("Vector search will not be available")
            self.client = None
            self.collection = None
    
    async def add_embeddings(
        self,
        document_id: str,
        chunks: List[str],
        embeddings: List[List[float]],
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Add embeddings to ChromaDB.
        
        Args:
            document_id: Document UUID
            chunks: List of text chunks
            embeddings: List of embedding vectors
            metadata: Optional metadata for the document
            
        Returns:
            bool: True if successful
        """
        if not self.collection:
            logger.error("ChromaDB collection not initialized")
            return False
        
        try:
            # Create IDs for each chunk
            ids = [f"{document_id}_{i}" for i in range(len(chunks))]
            
            # Prepare metadata for each chunk
            metadatas = [
                {
                    "document_id": document_id,
                    "chunk_index": i,
                    "text_preview": chunk[:200] if chunk else "",  # First 200 chars
                    **(metadata or {})
                }
                for i, chunk in enumerate(chunks)
            ]
            
            # Store in ChromaDB
            self.collection.add(
                ids=ids,
                embeddings=embeddings,
                documents=chunks,  # Store full text
                metadatas=metadatas
            )
            
            logger.info(f"Added {len(embeddings)} embeddings for document {document_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to add embeddings: {e}")
            return False
    
    async def search(
        self,
        query_embedding: List[float],
        limit: int = 10,
        filters: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Search for similar chunks using vector similarity.
        
        Args:
            query_embedding: Query vector
            limit: Maximum number of results
            filters: Optional metadata filters (e.g., {"document_id": "xxx"})
            
        Returns:
            dict: Search results with ids, distances, metadatas, documents
        """
        if not self.collection:
            logger.error("ChromaDB collection not initialized")
            return {"ids": [[]], "distances": [[]], "metadatas": [[]], "documents": [[]]}
        
        try:
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=limit,
                where=filters  # Apply metadata filters if provided
            )
            
            logger.info(f"Search returned {len(results['ids'][0])} results")
            return results
            
        except Exception as e:
            logger.error(f"Search failed: {e}")
            return {"ids": [[]], "distances": [[]], "metadatas": [[]], "documents": [[]]}
    
    async def delete_document(self, document_id: str) -> bool:
        """
        Delete all chunks for a document.
        
        Args:
            document_id: Document UUID
            
        Returns:
            bool: True if successful
        """
        if not self.collection:
            logger.error("ChromaDB collection not initialized")
            return False
        
        try:
            # Delete all chunks for this document
            self.collection.delete(
                where={"document_id": document_id}
            )
            
            logger.info(f"Deleted embeddings for document {document_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to delete embeddings: {e}")
            return False
    
    def get_collection_stats(self) -> Dict[str, Any]:
        """
        Get statistics about the collection.
        
        Returns:
            dict: Collection statistics
        """
        if not self.collection:
            return {"status": "not_initialized"}
        
        try:
            count = self.collection.count()
            return {
                "status": "healthy",
                "collection_name": self.collection_name,
                "total_embeddings": count,
                "host": f"{self.host}:{self.port}"
            }
        except Exception as e:
            logger.error(f"Failed to get collection stats: {e}")
            return {"status": "error", "error": str(e)}


# Global vector service instance
vector_service = VectorService()

