"""
Configuration settings for the MCP RAG Server.
Uses Pydantic Settings for environment variable management.
"""
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )
    
    # API Settings
    app_name: str = "MCP RAG Server"
    app_version: str = "0.1.0"
    api_prefix: str = "/api/v1"
    debug: bool = False
    
    # Server Settings
    host: str = "0.0.0.0"
    port: int = 8000
    
    # Database Settings
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_user: str = "mcp_user"
    postgres_password: str = "mcp_password"
    postgres_db: str = "mcp_db"
    
    @property
    def database_url(self) -> str:
        """Construct the database URL."""
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )
    
    @property
    def sync_database_url(self) -> str:
        """Construct the synchronous database URL for Alembic."""
        return (
            f"postgresql+psycopg2://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )
    
    # MinIO/S3 Settings
    minio_endpoint: str = "localhost:9000"
    minio_access_key: str = "minioadmin"
    minio_secret_key: str = "minioadmin"
    minio_bucket: str = "mcp-documents"
    minio_secure: bool = False  # Use HTTPS
    
    # Security Settings
    secret_key: str = "your-secret-key-change-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    
    # CORS Settings
    cors_origins: list[str] = ["http://localhost:3000", "http://localhost:8000"]
    
    # Upload Settings
    max_upload_size: int = 100 * 1024 * 1024  # 100MB
    allowed_mime_types: list[str] = [
        "application/pdf",
        "text/plain",
        "text/markdown",
        "application/msword",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ]
    
    # Kafka Settings
    kafka_bootstrap_servers: str = "localhost:9093"
    kafka_topic_document_uploaded: str = "document.uploaded"
    kafka_topic_document_processed: str = "document.processed"
    kafka_topic_document_error: str = "document.error"
    kafka_topic_text_extracted: str = "text.extracted"
    kafka_topic_ocr_completed: str = "ocr.completed"
    kafka_topic_chunks_created: str = "chunks.created"
    kafka_topic_embeddings_created: str = "embeddings.created"
    kafka_consumer_group: str = "mcp-workers"


# Global settings instance
settings = Settings()

