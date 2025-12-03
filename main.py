"""
MCP RAG Server - Main FastAPI application.
"""
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from src.core.config import settings
from src.api.routes import documents, search
from src.infrastructure.storage.minio_storage import storage_service
from src.infrastructure.messaging.kafka_publisher import event_publisher

# Configure logging
logging.basicConfig(
    level=logging.INFO if not settings.debug else logging.DEBUG,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan context manager for startup and shutdown events.
    """
    # Startup
    logger.info("Starting MCP RAG Server...")
    logger.info(f"MinIO endpoint: {settings.minio_endpoint}")
    logger.info(f"Database: {settings.postgres_host}:{settings.postgres_port}/{settings.postgres_db}")
    logger.info(f"Kafka: {settings.kafka_bootstrap_servers}")
    
    # Verify storage service is initialized
    try:
        storage_service._ensure_bucket_exists()
        logger.info("Storage service initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize storage service: {e}")
    
    # Start Kafka event publisher
    try:
        await event_publisher.start()
        logger.info("Kafka event publisher started successfully")
    except Exception as e:
        logger.error(f"Failed to start Kafka event publisher: {e}")
        logger.warning("Server will continue without event publishing")
    
    yield
    
    # Shutdown
    logger.info("Shutting down MCP RAG Server...")
    
    # Stop Kafka event publisher
    try:
        await event_publisher.stop()
        logger.info("Kafka event publisher stopped")
    except Exception as e:
        logger.error(f"Error stopping Kafka event publisher: {e}")


# Create FastAPI application
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="MCP Server for RAG (Retrieval Augmented Generation) with document management",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Import RAG router
from src.api.routes import rag

# Include routers
app.include_router(documents.router, prefix=settings.api_prefix)
app.include_router(search.router, prefix=settings.api_prefix)
app.include_router(rag.router, prefix=settings.api_prefix)


@app.get("/health")
async def health_check():
    """
    Health check endpoint.
    """
    return {
        "status": "healthy",
        "service": settings.app_name,
        "version": settings.app_version
    }


@app.get("/")
async def root():
    """
    Root endpoint with API information.
    """
    return {
        "service": settings.app_name,
        "version": settings.app_version,
        "docs": "/docs",
        "health": "/health"
    }


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level="info"
    )
