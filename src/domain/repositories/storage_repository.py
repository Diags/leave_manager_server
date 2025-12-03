"""
Storage repository interface (Port).
"""
from abc import ABC, abstractmethod
from typing import Optional


class IStorageRepository(ABC):
    """Interface for object storage operations."""
    
    @abstractmethod
    def generate_upload_url(
        self, s3_key: str, content_type: Optional[str] = None, expiration: int = 3600
    ) -> str:
        """Generate pre-signed upload URL."""
        pass
    
    @abstractmethod
    def generate_download_url(self, s3_key: str, expiration: int = 3600) -> str:
        """Generate pre-signed download URL."""
        pass
    
    @abstractmethod
    def delete_object(self, s3_key: str) -> bool:
        """Delete an object."""
        pass
    
    @abstractmethod
    def object_exists(self, s3_key: str) -> bool:
        """Check if object exists."""
        pass
    
    @abstractmethod
    def download_object(self, s3_key: str) -> bytes:
        """Download object content."""
        pass

