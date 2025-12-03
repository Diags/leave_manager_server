"""
Database initialization script.
Run this after starting Postgres and MinIO with docker-compose.
"""
import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import create_engine, text
from src.core.config import settings
from src.infrastructure.database.base import Base
from src.infrastructure.database.models import Document
from src.infrastructure.storage.minio_storage import storage_service


def init_database():
    """Initialize the database with tables."""
    print("Initializing database...")
    print(f"Database URL: {settings.sync_database_url}")
    
    try:
        # Create engine
        engine = create_engine(settings.sync_database_url)
        
        # Test connection
        with engine.connect() as conn:
            result = conn.execute(text("SELECT version()"))
            version = result.fetchone()[0]
            print(f"✓ Connected to PostgreSQL: {version}")
        
        # Create all tables
        Base.metadata.create_all(bind=engine)
        print("✓ Database tables created successfully")
        
        # Verify tables
        with engine.connect() as conn:
            result = conn.execute(text(
                "SELECT tablename FROM pg_tables WHERE schemaname = 'public'"
            ))
            tables = [row[0] for row in result.fetchall()]
            print(f"✓ Tables in database: {', '.join(tables)}")
        
        engine.dispose()
        
    except Exception as e:
        print(f"✗ Database initialization failed: {e}")
        sys.exit(1)


def init_storage():
    """Initialize MinIO storage."""
    print("\nInitializing storage...")
    print(f"MinIO endpoint: {settings.minio_endpoint}")
    print(f"Bucket: {settings.minio_bucket}")
    
    try:
        # Storage service initialization happens in __init__
        # Just verify it's working
        storage_service._ensure_bucket_exists()
        print(f"✓ MinIO bucket '{settings.minio_bucket}' is ready")
        
    except Exception as e:
        print(f"✗ Storage initialization failed: {e}")
        sys.exit(1)


def main():
    """Main initialization function."""
    print("=" * 60)
    print("MCP RAG Server - Database Initialization")
    print("=" * 60)
    
    init_database()
    init_storage()
    
    print("\n" + "=" * 60)
    print("✓ Initialization complete!")
    print("=" * 60)
    print("\nYou can now start the MCP server:")
    print("  uv run uvicorn main:app --reload")
    print("\nOr with Docker:")
    print("  docker-compose up -d mcp-server")
    print("\nAPI Documentation: http://localhost:8000/docs")


if __name__ == "__main__":
    main()

