"""
Event repository interface (Port) for messaging.
"""
from abc import ABC, abstractmethod
from typing import Dict, Any


class IEventPublisher(ABC):
    """Interface for publishing domain events."""
    
    @abstractmethod
    async def publish_document_uploaded(
        self,
        document_id: str,
        s3_key: str,
        filename: str,
        mime_type: str,
        size_bytes: int,
        user_id: str,
        metadata: Dict[str, Any]
    ) -> bool:
        """Publish document uploaded event."""
        pass
    
    @abstractmethod
    async def publish_document_processed(
        self,
        document_id: str,
        status: str,
        processing_time_seconds: float,
        steps_completed: list[str],
        error: str = None
    ) -> bool:
        """Publish document processed event."""
        pass

