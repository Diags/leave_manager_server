"""
Kafka event publisher for async messaging.
"""
import json
import logging
from typing import Optional
from aiokafka import AIOKafkaProducer
from aiokafka.errors import KafkaError
from src.core.config import settings
from src.infrastructure.messaging.event_schemas import (
    DocumentUploadedEvent,
    TextExtractedEvent,
    OCRCompletedEvent,
    ChunksCreatedEvent,
    EmbeddingsCreatedEvent,
    DocumentProcessedEvent,
    DocumentErrorEvent,
    BaseEvent
)

logger = logging.getLogger(__name__)


class EventPublisher:
    """Kafka event publisher with connection pooling."""
    
    def __init__(self):
        """Initialize the event publisher."""
        self.producer: Optional[AIOKafkaProducer] = None
        self.bootstrap_servers = settings.kafka_bootstrap_servers
    
    async def start(self):
        """Start the Kafka producer."""
        try:
            self.producer = AIOKafkaProducer(
                bootstrap_servers=self.bootstrap_servers,
                value_serializer=lambda v: json.dumps(v).encode('utf-8'),
                compression_type='gzip',
                max_batch_size=16384,
                linger_ms=10
            )
            await self.producer.start()
            logger.info(f"Kafka producer started: {self.bootstrap_servers}")
        except KafkaError as e:
            logger.error(f"Failed to start Kafka producer: {e}")
            raise
    
    async def stop(self):
        """Stop the Kafka producer."""
        if self.producer:
            await self.producer.stop()
            logger.info("Kafka producer stopped")
    
    async def _publish(self, topic: str, event: BaseEvent) -> bool:
        """
        Publish an event to a Kafka topic.
        
        Args:
            topic: Kafka topic name
            event: Event object to publish
            
        Returns:
            bool: True if successfully published
        """
        if not self.producer:
            logger.warning("Kafka producer not started, cannot publish event")
            return False
        
        try:
            # Convert Pydantic model to dict
            event_data = event.model_dump(mode='json')
            
            # Publish to Kafka
            await self.producer.send_and_wait(topic, value=event_data)
            
            logger.info(f"Published event to {topic}: {event.event_type}")
            logger.debug(f"Event data: {event_data}")
            return True
            
        except KafkaError as e:
            logger.error(f"Failed to publish event to {topic}: {e}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error publishing event: {e}")
            return False
    
    async def publish_document_uploaded(
        self,
        document_id: str,
        s3_key: str,
        filename: str,
        mime_type: str,
        size_bytes: int,
        user_id: str,
        metadata: dict = None
    ) -> bool:
        """Publish document uploaded event."""
        event = DocumentUploadedEvent(
            document_id=document_id,
            s3_key=s3_key,
            filename=filename,
            mime_type=mime_type,
            size_bytes=size_bytes,
            user_id=user_id,
            metadata=metadata or {}
        )
        return await self._publish(settings.kafka_topic_document_uploaded, event)
    
    async def publish_text_extracted(
        self,
        document_id: str,
        extraction_method: str,
        char_count: int,
        language: Optional[str] = None,
        success: bool = True,
        error: Optional[str] = None
    ) -> bool:
        """Publish text extracted event."""
        event = TextExtractedEvent(
            document_id=document_id,
            extraction_method=extraction_method,
            char_count=char_count,
            language=language,
            success=success,
            error=error
        )
        return await self._publish(settings.kafka_topic_text_extracted, event)
    
    async def publish_ocr_completed(
        self,
        document_id: str,
        pages_processed: int,
        char_count: int,
        confidence: Optional[float] = None,
        success: bool = True,
        error: Optional[str] = None
    ) -> bool:
        """Publish OCR completed event."""
        event = OCRCompletedEvent(
            document_id=document_id,
            pages_processed=pages_processed,
            char_count=char_count,
            confidence=confidence,
            success=success,
            error=error
        )
        return await self._publish(settings.kafka_topic_ocr_completed, event)
    
    async def publish_chunks_created(
        self,
        document_id: str,
        chunk_count: int,
        total_tokens: int,
        chunking_strategy: str = "recursive",
        success: bool = True,
        error: Optional[str] = None
    ) -> bool:
        """Publish chunks created event."""
        event = ChunksCreatedEvent(
            document_id=document_id,
            chunk_count=chunk_count,
            total_tokens=total_tokens,
            chunking_strategy=chunking_strategy,
            success=success,
            error=error
        )
        return await self._publish(settings.kafka_topic_chunks_created, event)
    
    async def publish_embeddings_created(
        self,
        document_id: str,
        chunk_count: int,
        embedding_model: str,
        vector_dimension: int,
        success: bool = True,
        error: Optional[str] = None
    ) -> bool:
        """Publish embeddings created event."""
        event = EmbeddingsCreatedEvent(
            document_id=document_id,
            chunk_count=chunk_count,
            embedding_model=embedding_model,
            vector_dimension=vector_dimension,
            success=success,
            error=error
        )
        return await self._publish(settings.kafka_topic_embeddings_created, event)
    
    async def publish_document_processed(
        self,
        document_id: str,
        status: str,
        processing_time_seconds: float,
        steps_completed: list[str],
        error: Optional[str] = None
    ) -> bool:
        """Publish document processed event."""
        event = DocumentProcessedEvent(
            document_id=document_id,
            status=status,
            processing_time_seconds=processing_time_seconds,
            steps_completed=steps_completed,
            error=error
        )
        return await self._publish(settings.kafka_topic_document_processed, event)
    
    async def publish_document_error(
        self,
        document_id: str,
        error_message: str,
        error_type: str,
        step_failed: str,
        retry_count: int = 0
    ) -> bool:
        """Publish document error event."""
        event = DocumentErrorEvent(
            document_id=document_id,
            error_message=error_message,
            error_type=error_type,
            step_failed=step_failed,
            retry_count=retry_count
        )
        return await self._publish(settings.kafka_topic_document_error, event)


# Global event publisher instance
event_publisher = EventPublisher()

