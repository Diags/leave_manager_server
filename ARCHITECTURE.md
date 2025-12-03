# Architecture - MCP RAG Server

## 🏗️ Hexagonal Architecture (Clean Architecture)

### Layered Structure

```
leave_manager_server_mcp/
├── src/
│   ├── domain/              # Core Business Logic (Pure)
│   │   ├── entities/        # Business entities (Document, DocumentContent, Chunk)
│   │   ├── repositories/    # Repository interfaces (Ports)
│   │   └── services/        # Domain services (business rules)
│   │
│   ├── application/         # Use Cases & Orchestration
│   │   ├── commands/        # Write operations (CreateDocument, ConfirmUpload)
│   │   ├── queries/         # Read operations (GetDocument, SearchDocuments)
│   │   └── handlers/        # Command/Query handlers
│   │
│   ├── infrastructure/      # External Systems (Adapters)
│   │   ├── database/        # PostgreSQL + SQLAlchemy
│   │   ├── storage/         # MinIO S3
│   │   ├── messaging/       # Kafka events
│   │   └── vector/          # ChromaDB
│   │
│   ├── api/                 # HTTP Interface
│   │   ├── routes/          # FastAPI endpoints
│   │   ├── schemas/         # Request/Response DTOs
│   │   └── middleware/      # Auth, CORS, etc.
│   │
│   └── core/                # Shared Config
│       ├── config.py        # Settings
│       └── security.py      # Auth helpers
│
└── workers/                 # Event Consumers
    ├── base_worker.py       # Base class
    ├── text_extraction_worker.py
    ├── chunking_worker.py
    └── embedding_worker.py
```

### Dependencies Flow

```
API Layer
    ↓ depends on
Application Layer
    ↓ depends on
Domain Layer (no external dependencies!)
    ↑ implemented by
Infrastructure Layer
```

### Key Principles

1. **Domain is pure**: No SQLAlchemy, no Kafka, no external libs in domain/
2. **Ports & Adapters**: Domain defines interfaces (ports), infrastructure implements (adapters)
3. **Dependency Inversion**: High-level doesn't depend on low-level
4. **CQRS-lite**: Commands (write) vs Queries (read) separated
5. **Event-driven**: Domain events published via Kafka

---

## 🔄 Data Flow

### Write Operation (Command)

```
Client Request
    ↓
API Route (FastAPI)
    ↓
Command Handler (Application)
    ↓
Domain Service (Business Logic)
    ↓
Repository Interface (Port)
    ↓
Repository Implementation (Adapter)
    ↓
Database/Storage (Infrastructure)
    ↓
Domain Event Published
    ↓
Kafka Topic
```

### Read Operation (Query)

```
Client Request
    ↓
API Route (FastAPI)
    ↓
Query Handler (Application)
    ↓
Repository Interface (Port)
    ↓
Repository Implementation (Adapter)
    ↓
Database (Infrastructure)
    ↓
Response DTO
    ↓
Client
```

### Event Processing (Worker)

```
Kafka Event
    ↓
Worker (Consumer)
    ↓
Download from MinIO
    ↓
Process (Extract/Chunk/Embed)
    ↓
Store Result (DB/ChromaDB)
    ↓
Publish New Event
    ↓
Kafka Topic
```

---

## 🎯 Benefits of This Architecture

### 1. Testability
- Domain logic testable without infrastructure
- Mock repositories easily
- Fast unit tests

### 2. Flexibility
- Swap PostgreSQL for MongoDB? Easy
- Change from Kafka to RabbitMQ? Easy
- Add REST, GraphQL, gRPC? Easy

### 3. Maintainability
- Clear separation of concerns
- Easy to find code
- New devs understand quickly

### 4. Scalability
- Scale layers independently
- Add features without breaking existing
- Clear upgrade paths

---

## 📊 Current Implementation Status

| Layer | Status | Files |
|-------|--------|-------|
| **Domain** | ✅ Complete | entities, repositories (interfaces) |
| **Application** | 🚧 In Progress | Use case handlers needed |
| **Infrastructure** | ✅ Complete | DB, Storage, Kafka, Vector |
| **API** | ✅ Complete | 10 endpoints |
| **Workers** | ✅ Complete | 3 workers |

---

## 🔧 How to Extend

### Add New Document Type

1. **Domain**: Add extractor interface in `domain/services/`
2. **Infrastructure**: Implement extractor in `infrastructure/`
3. **Worker**: Use extractor in worker
4. No changes needed in API!

### Add New Search Method

1. **Domain**: Add search interface in `domain/repositories/`
2. **Infrastructure**: Implement (e.g., Elasticsearch)
3. **Application**: Create query handler
4. **API**: Add endpoint
5. Clean separation!

---

**This architecture ensures the system remains maintainable as it grows** 🏗️

