"""
MinIO/S3 storage service for document management.
"""
import logging
from typing import Optional
from datetime import timedelta
import boto3
from botocore.client import Config
from botocore.exceptions import ClientError
from src.core.config import settings

logger = logging.getLogger(__name__)


class StorageService:
    """Service for interacting with MinIO/S3 storage."""
    
    def __init__(self):
        """Initialize the storage service with MinIO configuration."""
        self.endpoint = f"{'https' if settings.minio_secure else 'http'}://{settings.minio_endpoint}"
        self.bucket_name = settings.minio_bucket
        
        self.client = boto3.client(
            's3',
            endpoint_url=self.endpoint,
            aws_access_key_id=settings.minio_access_key,
            aws_secret_access_key=settings.minio_secret_key,
            config=Config(signature_version='s3v4'),
            region_name='us-east-1'  # MinIO doesn't care about region but boto3 requires it
        )
        
        # Ensure bucket exists
        self._ensure_bucket_exists()
    
    def _ensure_bucket_exists(self) -> None:
        """Create the bucket if it doesn't exist."""
        try:
            self.client.head_bucket(Bucket=self.bucket_name)
            logger.info(f"Bucket '{self.bucket_name}' already exists")
        except ClientError as e:
            error_code = e.response['Error']['Code']
            if error_code == '404':
                try:
                    self.client.create_bucket(Bucket=self.bucket_name)
                    logger.info(f"Created bucket '{self.bucket_name}'")
                except ClientError as create_error:
                    logger.error(f"Failed to create bucket: {create_error}")
                    raise
            else:
                logger.error(f"Error checking bucket: {e}")
                raise
    
    def generate_presigned_upload_url(
        self,
        s3_key: str,
        expiration: int = 3600,
        content_type: Optional[str] = None
    ) -> str:
        """
        Generate a pre-signed URL for uploading a file.
        
        Args:
            s3_key: The S3 key (path) where the file will be stored
            expiration: URL expiration time in seconds (default: 1 hour)
            content_type: MIME type of the file
            
        Returns:
            str: Pre-signed upload URL
        """
        try:
            params = {
                'Bucket': self.bucket_name,
                'Key': s3_key,
            }
            
            if content_type:
                params['ContentType'] = content_type
            
            url = self.client.generate_presigned_url(
                'put_object',
                Params=params,
                ExpiresIn=expiration
            )
            
            logger.info(f"Generated upload URL for key: {s3_key}")
            return url
            
        except ClientError as e:
            logger.error(f"Failed to generate upload URL: {e}")
            raise
    
    def generate_presigned_download_url(
        self,
        s3_key: str,
        expiration: int = 3600
    ) -> str:
        """
        Generate a pre-signed URL for downloading a file.
        
        Args:
            s3_key: The S3 key (path) of the file
            expiration: URL expiration time in seconds (default: 1 hour)
            
        Returns:
            str: Pre-signed download URL
        """
        try:
            url = self.client.generate_presigned_url(
                'get_object',
                Params={
                    'Bucket': self.bucket_name,
                    'Key': s3_key,
                },
                ExpiresIn=expiration
            )
            
            logger.info(f"Generated download URL for key: {s3_key}")
            return url
            
        except ClientError as e:
            logger.error(f"Failed to generate download URL: {e}")
            raise
    
    def delete_object(self, s3_key: str) -> bool:
        """
        Delete an object from storage.
        
        Args:
            s3_key: The S3 key (path) of the file to delete
            
        Returns:
            bool: True if deletion was successful
        """
        try:
            self.client.delete_object(
                Bucket=self.bucket_name,
                Key=s3_key
            )
            logger.info(f"Deleted object: {s3_key}")
            return True
            
        except ClientError as e:
            logger.error(f"Failed to delete object: {e}")
            return False
    
    def object_exists(self, s3_key: str) -> bool:
        """
        Check if an object exists in storage.
        
        Args:
            s3_key: The S3 key (path) to check
            
        Returns:
            bool: True if object exists
        """
        try:
            self.client.head_object(
                Bucket=self.bucket_name,
                Key=s3_key
            )
            return True
        except ClientError:
            return False


# Global storage service instance
storage_service = StorageService()

