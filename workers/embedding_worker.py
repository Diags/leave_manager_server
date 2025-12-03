"""
Embedding worker - generates vector embeddings for document chunks.

NOTE: This worker requires sentence-transformers which needs PyTorch.
For macOS x86_64, you may need to use Docker or alternative embedding solutions.

Alternative approaches:
1. Run in Docker (recommended for production)
2. Use OpenAI embeddings API (requires API key)
3. Use a lighter embedding library like 'transformers' with ONNX runtime
4. Run on Linux/Windows or macOS ARM64
"""
import logging
from typing import Dict, Any, Optional
from uuid import UUID
import asyncio

from workers.base_worker import BaseWorker
from src.core.config import settings
from src.infrastructure.messaging.kafka_publisher import event_publisher

logger = logging.getLogger(__name__)


class EmbeddingWorker(BaseWorker):
    """Worker for generating embeddings from document chunks."""
    
    def __init__(self):
        super().__init__(
            topic=settings.kafka_topic_chunks_created,
            group_id=f"{settings.kafka_consumer_group}-embedding",
            worker_name="EmbeddingWorker",
            max_retries=3,
            retry_delay=5
        )
        
        # Model configuration
        self.model_name = "all-MiniLM-L6-v2"  # Lightweight, good quality
        self.vector_dimension = 384  # Dimension for this model
        
        # Initialize embedding model
        self.model = None
        self._initialize_model()
    
    def _initialize_model(self):
        """Initialize the embedding model."""
        try:
            # Try to import sentence-transformers
            from sentence_transformers import SentenceTransformer
            
            logger.info(f"Loading embedding model: {self.model_name}")
            self.model = SentenceTransformer(self.model_name)
            logger.info("Embedding model loaded successfully")
            
        except ImportError:
            logger.error(
                "sentence-transformers not installed. "
                "For macOS x86_64, this may require Docker or alternative solutions."
            )
            logger.info("Alternative: Use OpenAI embeddings API or run in Docker")
            self.model = None
        except Exception as e:
            logger.error(f"Failed to load embedding model: {e}")
            self.model = None
    
    async def process_message(self, event_data: Dict[str, Any]):
        """
        Process chunks created event and generate embeddings.
        
        Args:
            event_data: Chunks created event data
        """
        document_id = event_data.get('document_id')
        chunk_count = event_data.get('chunk_count', 0)
        
        logger.info(f"Generating embeddings for document {document_id}")
        logger.info(f"Processing {chunk_count} chunks")
        
        if not self.model:
            logger.error("Embedding model not available")
            await event_publisher.publish_document_error(
                document_id=document_id,
                error_message="Embedding model not initialized",
                error_type="ModelNotAvailable",
                step_failed="embeddings"
            )
            return
        
        try:
            # TODO: Fetch chunks from document_chunks table
            # For MVP demonstration, using placeholder
            chunks = [f"Chunk {i} of document {document_id}" for i in range(chunk_count)]
            
            # Generate embeddings
            embeddings = await self._generate_embeddings(chunks)
            
            logger.info(f"Generated {len(embeddings)} embeddings")
            
            # TODO: Store embeddings in ChromaDB
            # await self._store_in_chromadb(document_id, chunks, embeddings)
            
            # TODO: Update document status to READY in database
            
            # Publish embeddings created event
            await event_publisher.publish_embeddings_created(
                document_id=document_id,
                chunk_count=len(embeddings),
                embedding_model=self.model_name,
                vector_dimension=self.vector_dimension,
                success=True
            )
            
            logger.info(f"Successfully generated embeddings for document {document_id}")
            
        except Exception as e:
            logger.error(f"Embedding generation failed for {document_id}: {e}")
            await event_publisher.publish_document_error(
                document_id=document_id,
                error_message=str(e),
                error_type=type(e).__name__,
                step_failed="embeddings"
            )
            raise
    
    async def _generate_embeddings(self, chunks: list[str]) -> list:
        """
        Generate embeddings for chunks.
        
        Args:
            chunks: List of text chunks
            
        Returns:
            list: List of embedding vectors
        """
        if not self.model:
            raise RuntimeError("Embedding model not available")
        
        # Run in thread pool to avoid blocking
        loop = asyncio.get_event_loop()
        embeddings = await loop.run_in_executor(
            None,
            self.model.encode,
            chunks
        )
        
        return embeddings
    
    async def _store_in_chromadb(
        self,
        document_id: str,
        chunks: list[str],
        embeddings: list
    ):
        """
        Store embeddings in ChromaDB.
        
        TODO: Implement ChromaDB storage
        
        Args:
            document_id: Document UUID
            chunks: List of text chunks
            embeddings: List of embedding vectors
        """
        # This will be implemented when VectorService is ready
        logger.info(f"Would store {len(embeddings)} embeddings for document {document_id}")
        
        # Example implementation:
        # from src.infrastructure.vector.chroma_vector import vector_service
        # await vector_service.add_embeddings(
        #     document_id=document_id,
        #     chunks=chunks,
        #     embeddings=embeddings
        # )


class OpenAIEmbeddingWorker(EmbeddingWorker):
    """
    Alternative embedding worker using OpenAI API.
    
    Requires: OPENAI_API_KEY environment variable
    """
    
    def __init__(self):
        super().__init__()
        self.model_name = "text-embedding-ada-002"
        self.vector_dimension = 1536
    
    def _initialize_model(self):
        """Initialize OpenAI client."""
        try:
            import openai
            import os
            
            api_key = os.getenv("OPENAI_API_KEY")
            if not api_key:
                logger.error("OPENAI_API_KEY not set")
                self.model = None
                return
            
            self.model = openai.OpenAI(api_key=api_key)
            logger.info("OpenAI embedding client initialized")
            
        except ImportError:
            logger.error("openai package not installed. Run: uv add openai")
            self.model = None
        except Exception as e:
            logger.error(f"Failed to initialize OpenAI client: {e}")
            self.model = None
    
    async def _generate_embeddings(self, chunks: list[str]) -> list:
        """Generate embeddings using OpenAI API."""
        if not self.model:
            raise RuntimeError("OpenAI client not available")
        
        embeddings = []
        for chunk in chunks:
            response = await asyncio.to_thread(
                self.model.embeddings.create,
                input=chunk,
                model=self.model_name
            )
            embeddings.append(response.data[0].embedding)
        
        return embeddings


if __name__ == "__main__":
    # Run the worker
    from workers.base_worker import run_worker
    
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    
    # Use OpenAI version if OPENAI_API_KEY is set, otherwise standard
    import os
    if os.getenv("OPENAI_API_KEY"):
        logger.info("Using OpenAI embeddings")
        worker = OpenAIEmbeddingWorker()
    else:
        logger.info("Using local embeddings (sentence-transformers)")
        worker = EmbeddingWorker()
    
    run_worker(worker)

