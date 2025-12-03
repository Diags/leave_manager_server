"""
Chunking worker - splits documents into semantic chunks for RAG.
"""
import logging
from typing import Dict, Any
from uuid import UUID
import asyncio
import tiktoken
from langchain_text_splitters import RecursiveCharacterTextSplitter

from workers.base_worker import BaseWorker
from src.core.config import settings
from src.infrastructure.messaging.kafka_publisher import event_publisher

logger = logging.getLogger(__name__)


class ChunkingWorker(BaseWorker):
    """Worker for splitting documents into chunks."""
    
    def __init__(self):
        super().__init__(
            topic=settings.kafka_topic_text_extracted,
            group_id=f"{settings.kafka_consumer_group}-chunking",
            worker_name="ChunkingWorker",
            max_retries=3,
            retry_delay=5
        )
        
        # Initialize text splitter
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=512,  # Target tokens per chunk
            chunk_overlap=50,  # Overlap between chunks
            length_function=self._count_tokens,
            separators=["\n\n", "\n", ". ", " ", ""]  # Try these in order
        )
        
        # Initialize tokenizer for counting
        try:
            self.encoding = tiktoken.get_encoding("cl100k_base")  # GPT-4 encoding
        except Exception:
            # Fallback to simple character-based counting
            self.encoding = None
            logger.warning("Could not load tiktoken encoding, using character count")
    
    def _count_tokens(self, text: str) -> int:
        """
        Count tokens in text.
        
        Args:
            text: Text to count tokens for
            
        Returns:
            int: Number of tokens
        """
        if self.encoding:
            return len(self.encoding.encode(text))
        else:
            # Fallback: approximate 1 token = 4 characters
            return len(text) // 4
    
    async def process_message(self, event_data: Dict[str, Any]):
        """
        Process text extracted event and create chunks.
        
        Args:
            event_data: Text extracted event data
        """
        document_id = event_data.get('document_id')
        extraction_method = event_data.get('extraction_method')
        char_count = event_data.get('char_count', 0)
        
        logger.info(f"Creating chunks for document {document_id}")
        logger.info(f"Extraction method: {extraction_method}, Characters: {char_count}")
        
        try:
            # For MVP: We'll need to fetch the text from document_content table
            # For now, we'll use placeholder text to demonstrate the chunking
            # TODO: Add database connection to fetch actual text
            
            # Placeholder for demonstration
            text = f"Sample extracted text from document {document_id}. " * 100
            
            # Split text into chunks
            chunks = await self._create_chunks(text)
            
            # Calculate total tokens
            total_tokens = sum(self._count_tokens(chunk) for chunk in chunks)
            
            logger.info(f"Created {len(chunks)} chunks with {total_tokens} total tokens")
            
            # TODO: Store chunks in document_chunks table
            # await self._store_chunks(document_id, chunks)
            
            # Publish chunks created event
            await event_publisher.publish_chunks_created(
                document_id=document_id,
                chunk_count=len(chunks),
                total_tokens=total_tokens,
                chunking_strategy="recursive",
                success=True
            )
            
            logger.info(f"Successfully processed chunking for document {document_id}")
            
        except Exception as e:
            logger.error(f"Chunking failed for {document_id}: {e}")
            await event_publisher.publish_document_error(
                document_id=document_id,
                error_message=str(e),
                error_type=type(e).__name__,
                step_failed="chunking"
            )
            raise
    
    async def _create_chunks(self, text: str) -> list[str]:
        """
        Split text into chunks.
        
        Args:
            text: Text to split
            
        Returns:
            list: List of text chunks
        """
        # Run in thread pool to avoid blocking
        loop = asyncio.get_event_loop()
        chunks = await loop.run_in_executor(
            None,
            self.text_splitter.split_text,
            text
        )
        
        return chunks
    
    async def _store_chunks(self, document_id: str, chunks: list[str]):
        """
        Store chunks in database.
        
        TODO: Implement database storage
        
        Args:
            document_id: Document UUID
            chunks: List of text chunks
        """
        # This will be implemented when we add database connection
        # For now, just log
        logger.info(f"Would store {len(chunks)} chunks for document {document_id}")
        
        # Example implementation:
        # async with self.SessionLocal() as session:
        #     for i, chunk_text in enumerate(chunks):
        #         chunk = DocumentChunk(
        #             document_id=UUID(document_id),
        #             chunk_index=i,
        #             content=chunk_text,
        #             token_count=self._count_tokens(chunk_text),
        #             start_pos=None,  # Could calculate if needed
        #             end_pos=None,
        #             metadata_={"method": "recursive"}
        #         )
        #         session.add(chunk)
        #     await session.commit()


if __name__ == "__main__":
    # Run the worker
    from workers.base_worker import run_worker
    
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    
    worker = ChunkingWorker()
    run_worker(worker)

