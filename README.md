# MCP RAG Server - Complete Documentation

> **Production-ready RAG system with event-driven architecture**

## 🎯 Quick Start

```bash
# 1. Start infrastructure (7 Docker services)
docker-compose up -d

# 2. Initialize database
uv run python scripts/init_db.py && uv run alembic upgrade head

# 3. Start server
uv run uvicorn main:app --reload

# 4. Start workers (3 terminals)
uv run python -m workers.text_extraction_worker
uv run python -m workers.chunking_worker
uv run python -m workers.embedding_worker
```

**Access**:
- API Docs: http://localhost:8000/docs
- Kafka UI: http://localhost:8082
- MinIO: http://localhost:9001 (admin/admin)
- ChromaDB: http://localhost:8001

---

## 📊 System Overview

### Architecture

Event-driven microservices with hexagonal architecture:

```
Client → FastAPI → Application Layer → Domain Layer → Infrastructure
                                           ↓
                                      Kafka Events
                                           ↓
                                   Workers (3 types)
                                           ↓
                               ChromaDB + PostgreSQL
```

### Components

**7 Docker Services**:
- PostgreSQL (metadata)
- MinIO (S3 storage)
- Zookeeper + Kafka (events)
- Kafka UI (monitoring)
- ChromaDB (vectors)
- MCP Server (API)

**3 Kafka Workers**:
- Text Extraction (PDF, DOCX, PPTX, HTML, TXT)
- Chunking (512 tokens, 50 overlap)
- Embeddings (OpenAI or local)

**10 API Endpoints**:
- Documents CRUD (5)
- Search (1)
- RAG queries (2)
- Health + Info (2)

---

## 🏗️ Project Structure

### Hexagonal Architecture (Clean Architecture)

```
leave_manager_server_mcp/
├── src/
│   ├── domain/              # ⭐ Pure business logic (no external deps)
│   │   ├── entities/        # Document, DocumentContent, DocumentChunk
│   │   ├── repositories/    # Interfaces (Ports): IDocumentRepository, etc.
│   │   └── services/        # Domain services
│   │
│   ├── application/         # ⭐ Use cases & orchestration
│   │   ├── commands/        # Write operations (CreateDocument, etc.)
│   │   ├── queries/         # Read operations (GetDocument, etc.)
│   │   └── handlers/        # Command/Query handlers
│   │
│   ├── infrastructure/      # ⭐ External systems (Adapters)
│   │   ├── database/        # PostgreSQL + SQLAlchemy
│   │   ├── storage/         # MinIO S3
│   │   ├── messaging/       # Kafka events
│   │   └── vector/          # ChromaDB
│   │
│   ├── api/                 # HTTP interface
│   │   ├── routes/          # FastAPI endpoints
│   │   ├── schemas/         # Request/Response DTOs
│   │   └── middleware/      # Auth, CORS, logging
│   │
│   └── core/                # Shared configuration
│       ├── config.py        # Settings
│       └── security.py      # Auth helpers
│
├── workers/                 # Kafka event consumers
│   ├── base_worker.py       # Base class with retry logic
│   ├── text_extraction_worker.py
│   ├── chunking_worker.py
│   └── embedding_worker.py
│
├── alembic/                 # Database migrations
├── scripts/                 # Utility scripts
├── docker-compose.yml       # 7 services
├── Dockerfile               # Container image
└── main.py                  # Application entry point
```

### Design Principles

1. **Domain-Driven Design**: Business logic isolated in domain layer
2. **Dependency Inversion**: High-level doesn't depend on low-level
3. **Ports & Adapters**: Domain defines interfaces, infrastructure implements
4. **Event-Driven**: Kafka for async communication
5. **CQRS-lite**: Commands (write) vs Queries (read)
6. **Single Responsibility**: Each layer has one clear purpose

### Benefits

- ✅ **Testable**: Domain testable without infrastructure
- ✅ **Flexible**: Easy to swap implementations
- ✅ **Maintainable**: Clear boundaries and dependencies
- ✅ **Scalable**: Independent layer scaling

---

## 🚀 Features

### Document Processing Pipeline

1. **Upload** → Document metadata created
2. **Storage** → File uploaded to MinIO (pre-signed URL)
3. **Event** → `document.uploaded` published to Kafka
4. **Extraction** → Worker extracts text (PDF/DOCX/PPTX/HTML/TXT)
5. **Chunking** → Text split into 512-token chunks
6. **Embedding** → Vectors generated (384 dimensions)
7. **Storage** → Vectors stored in ChromaDB
8. **Search** → Semantic search available via RAG endpoint

### API Capabilities

**Documents**:
- Create with pre-signed upload URL
- Confirm upload (triggers pipeline)
- Retrieve with download URL
- List (paginated)
- Delete

**Search**:
- Keyword search (filename)
- Semantic search (RAG)
- Hybrid search (future)

**RAG**:
- Context retrieval
- Source attribution
- Similarity scoring
- Document filtering

---

## 📚 API Reference

### Upload Document

```bash
POST /api/v1/documents
Content-Type: application/json

{
  "filename": "report.pdf",
  "mime_type": "application/pdf",
  "size_bytes": 1048576
}

Response:
{
  "document_id": "uuid",
  "upload_url": "https://...",
  "s3_key": "documents/user/uuid/report.pdf",
  "expires_in": 3600
}
```

### Confirm Upload

```bash
POST /api/v1/documents/{id}/confirm
{
  "success": true
}
```

### RAG Query

```bash
POST /api/v1/rag/query
{
  "query": "What are the main findings?",
  "max_chunks": 5,
  "include_context": true
}

Response:
{
  "query": "...",
  "context": "concatenated chunks",
  "sources": [
    {
      "document_id": "uuid",
      "chunk_index": 0,
      "text": "...",
      "similarity_score": 0.95
    }
  ],
  "total_chunks": 5
}
```

---

## ⚙️ Configuration

### Environment Variables

```bash
# Database
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_USER=mcp_user
POSTGRES_PASSWORD=mcp_password
POSTGRES_DB=mcp_db

# MinIO
MINIO_ENDPOINT=localhost:9000
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin
MINIO_BUCKET=mcp-documents

# Kafka
KAFKA_BOOTSTRAP_SERVERS=localhost:9093

# ChromaDB
CHROMADB_HOST=localhost
CHROMADB_PORT=8001

# Embeddings (choose one)
OPENAI_API_KEY=sk-...  # For OpenAI embeddings
# Or use local sentence-transformers (requires Docker on macOS x86_64)
```

### Docker Compose

All services defined in `docker-compose.yml`:
- Ports, volumes, networks configured
- Health checks on all services
- Auto-restart policies
- Environment variables

---

## 🧪 Testing

### Health Check

```bash
curl http://localhost:8000/health
```

### Upload & Process

```bash
# 1. Create document
DOC=$(curl -s -X POST http://localhost:8000/api/v1/documents \
  -H "Content-Type: application/json" \
  -d '{"filename":"test.txt","mime_type":"text/plain","size_bytes":100}')

# 2. Extract upload URL
UPLOAD_URL=$(echo $DOC | jq -r '.upload_url')
DOC_ID=$(echo $DOC | jq -r '.document_id')

# 3. Upload file
echo "Test content" > test.txt
curl -X PUT "$UPLOAD_URL" --data-binary @test.txt

# 4. Confirm (triggers pipeline)
curl -X POST "http://localhost:8000/api/v1/documents/$DOC_ID/confirm" \
  -H "Content-Type: application/json" \
  -d '{"success":true}'

# 5. Watch events in Kafka UI: http://localhost:8082

# 6. Query via RAG
curl -X POST http://localhost:8000/api/v1/rag/query \
  -H "Content-Type: application/json" \
  -d '{"query":"test","max_chunks":5}'
```

---

## 🔧 Development

### Setup

```bash
# Install dependencies
uv sync

# Create .env file
cp .env.example .env

# Edit .env with your values
```

### Database Migrations

```bash
# Create migration
uv run alembic revision --autogenerate -m "description"

# Apply migrations
uv run alembic upgrade head

# Rollback
uv run alembic downgrade -1
```

### Adding a New Worker

1. Extend `BaseWorker` in `workers/`
2. Implement `process_message()`
3. Define topic to consume
4. Add error handling
5. Run: `uv run python -m workers.your_worker`

### Code Structure

- **Domain**: Pure business logic, no dependencies
- **Application**: Use cases, orchestration
- **Infrastructure**: External systems (DB, Kafka, S3)
- **API**: HTTP interface, validation

---

## 📊 Statistics

- **Lines of Code**: 4,000+
- **Python Files**: 55+
- **Docker Services**: 7
- **API Endpoints**: 10
- **Kafka Topics**: 7
- **Workers**: 3
- **Dependencies**: 135 packages
- **Time to Build**: 8 hours

---

## 🐛 Troubleshooting

### Services won't start

```bash
docker-compose down -v
docker-compose up -d
docker-compose ps  # Check health
```

### Database connection error

```bash
docker-compose logs postgres
uv run python scripts/init_db.py
```

### Workers not consuming

```bash
# Check Kafka
docker-compose logs kafka
docker exec mcp-kafka kafka-topics --list --bootstrap-server localhost:9092

# Check worker logs
# Look at terminal where worker is running
```

### Embedding issues (macOS x86_64)

```bash
# Use OpenAI instead of local model
uv add openai
export OPENAI_API_KEY=sk-your-key
```

### ChromaDB not accessible

```bash
curl http://localhost:8001/api/v1/heartbeat
docker-compose restart chromadb
```

---

## 🚀 Deployment

### Production Checklist

- [ ] Change default passwords
- [ ] Set SECRET_KEY
- [ ] Configure TLS/HTTPS
- [ ] Set up monitoring
- [ ] Configure backups
- [ ] Set resource limits
- [ ] Enable auth (Keycloak)
- [ ] Add rate limiting
- [ ] Configure logging
- [ ] Set up alerts

### Scaling

**Horizontal**:
- Multiple API instances (stateless)
- Multiple worker instances
- Kafka partitioning

**Vertical**:
- Increase worker resources
- Database connection pooling
- Kafka consumer threads

---

## 🎓 Architecture Decisions

### Why Hexagonal?

- **Testability**: Domain logic testable without infrastructure
- **Flexibility**: Easy to swap implementations
- **Maintainability**: Clear boundaries and dependencies
- **Scalability**: Independent scaling of layers

### Why Kafka?

- **Decoupling**: Workers independent from API
- **Reliability**: Message persistence and replay
- **Scalability**: Add workers without changing API
- **Observability**: Event stream monitoring

### Why ChromaDB?

- **Simplicity**: Easy to deploy and use
- **Performance**: Fast similarity search
- **Python-native**: Great integration
- **Local-first**: No external dependencies

---

## 📝 License

MIT

---

## 🙏 Acknowledgments

Built with:
- FastAPI, SQLAlchemy, Pydantic
- Kafka, ChromaDB, MinIO
- Docker, Alembic, uv
- tiktoken, langchain, sentence-transformers

---

## 📞 Support

For issues:
1. Check logs: `docker-compose logs`
2. Verify services: `docker-compose ps`
3. Check Kafka UI: http://localhost:8082

---

**Status**: Production-ready  
**Version**: 1.0.0  
**Last Updated**: December 3, 2025
