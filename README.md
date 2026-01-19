# RAG System - PDF Upload & Question Answering

A production-ready RAG (Retrieval Augmented Generation) system that allows you to upload PDF documents, store them in S3, embed them into pgvector, and ask questions using AI.

## 🚀 Features

- **PDF Upload**: Upload PDFs to S3 and automatically process them
- **Text Extraction**: Extract text from PDFs using pdfplumber (with table support)
- **Smart Chunking**: Token-based text chunking with overlap
- **Vector Embeddings**: Generate embeddings using AIML API
- **PGVector Storage**: Store embeddings in PostgreSQL with pgvector
- **Semantic Search**: Find relevant chunks using vector similarity
- **AI-Powered Answers**: Get answers to questions using LLM with context
- **Multi-Tenancy**: Support for multiple tenants
- **S3 Integration**: Store PDFs in AWS S3 with presigned URLs

## 📋 Prerequisites

- Python 3.10+
- PostgreSQL with pgvector extension
- AWS S3 bucket
- AIML API key

## 🛠️ Installation

1. **Install dependencies**:
```bash
pip install -r requirements.txt
```

2. **Configure environment variables** (`.env`):
```env
# Database
POSTGRES_URL=postgresql://user:pass@host:5432/dbname

# AIML API
AIML_API_KEY=your_aiml_api_key
AIML_BASE_URL=https://api.aimlapi.com/v1

# AWS S3
AWS_ACCESS_KEY_ID=your_access_key
AWS_SECRET_ACCESS_KEY=your_secret_key
AWS_REGION=eu-north-1
S3_BUCKET_NAME=your_bucket_name
S3_FOLDER_PREFIX=UserUploads

# Embedding Model
EMBEDDING_MODEL=text-embedding-3-small
EMBEDDING_DIMENSION=1536

# LLM Model
LLM_MODEL=gpt-4o-mini
LLM_TEMPERATURE=0.7
LLM_MAX_TOKENS=1000

# RAG Settings
RAG_TOP_K=5
DEFAULT_TENANT_ID=default
```

3. **Run database migration**:
```bash
python migrate_db.py
```

## 🚀 Usage

### Start the API Server

```bash
python main.py
```

Or with uvicorn:
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at `http://localhost:8000`

### API Endpoints

#### 1. Upload Document

```bash
curl -X POST http://localhost:8000/upload \
  -F "file=@document.pdf" \
  -F "tenant_id=my-tenant" \
  -F "title=My Document"
```

Response:
```json
{
  "id": "uuid",
  "tenant_id": "my-tenant",
  "title": "My Document",
  "filename": "document.pdf",
  "s3_url": "https://...",
  "file_size_bytes": 123456,
  "total_chunks": 42,
  "status": "completed",
  "created_at": "2026-01-19T12:00:00"
}
```

#### 2. Query Documents

```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{
    "question": "What is the main topic?",
    "tenant_id": "my-tenant",
    "top_k": 5
  }'
```

Response:
```json
{
  "answer": "The main topic is...",
  "sources": [
    {
      "chunk_id": "uuid",
      "document_id": "uuid",
      "chunk_index": 0,
      "content": "...",
      "similarity": 0.95
    }
  ],
  "metadata": {
    "chunks_found": 5,
    "question": "What is the main topic?",
    "model": "gpt-4o-mini",
    "top_k": 5
  }
}
```

#### 3. List Documents

```bash
curl "http://localhost:8000/documents?tenant_id=my-tenant&limit=10"
```

#### 4. Get Document

```bash
curl http://localhost:8000/documents/{document_id}
```

#### 5. Delete Document

```bash
curl -X DELETE http://localhost:8000/documents/{document_id}
```

#### 6. Download Document

```bash
curl http://localhost:8000/documents/{document_id}/download
```

Returns a presigned S3 URL valid for 1 hour.

## 📁 Project Structure

```
injest_rag/
├── main.py                 # FastAPI application
├── config.py               # Configuration management
├── database.py             # Database connection
├── models.py               # SQLAlchemy models
├── s3_service.py           # S3 operations
├── chunker.py              # Text extraction & chunking
├── embedding.py            # Embedding generation
├── vector_store.py         # PGVector operations
├── rag_service.py          # RAG query logic
├── migrate_db.py           # Database migration script
├── requirements.txt        # Dependencies
└── .env                    # Environment variables
```

## 🔧 Configuration

### Embedding Models

Supported via AIML API:
- `text-embedding-3-small` (1536 dims) - Fast & cost-effective
- `text-embedding-3-large` (3072 dims) - Higher quality
- `text-embedding-ada-002` (1536 dims) - Legacy

### LLM Models

Supported via AIML API:
- `gpt-4o-mini` - Fast & cost-effective (recommended)
- `gpt-4o` - Higher quality
- `gpt-4-turbo` - Best quality

### Chunking Parameters

- `CHUNK_SIZE`: Token count per chunk (default: 350)
- `CHUNK_OVERLAP`: Overlap between chunks (default: 50)

### RAG Parameters

- `RAG_TOP_K`: Number of chunks to retrieve (default: 5)

## 🧪 Testing

1. **Upload a test PDF**:
```bash
python test_upload.py
```

2. **Query the system**:
```bash
python test_query.py
```

## 🔮 Future: MCP Server

This system can be converted into an MCP (Model Context Protocol) server to allow any MCP client (assistants, LLMs) to access the RAG functionality.

### MCP Tools (Planned)

- `upload_document` - Upload and process PDFs
- `query_documents` - Ask questions
- `list_documents` - Get document list
- `delete_document` - Remove documents

## 📊 Database Schema

### `documents` Table

| Column | Type | Description |
|--------|------|-------------|
| id | UUID | Primary key |
| tenant_id | VARCHAR(128) | Tenant identifier |
| title | VARCHAR(255) | Document title |
| filename | VARCHAR(255) | Original filename |
| s3_url | TEXT | S3 URL |
| s3_key | TEXT | S3 object key |
| file_size_bytes | BIGINT | File size |
| total_chunks | INTEGER | Number of chunks |
| status | VARCHAR(50) | Processing status |
| metadata | JSON | Additional metadata |
| created_at | TIMESTAMP | Creation timestamp |

### `document_chunks` Table

| Column | Type | Description |
|--------|------|-------------|
| id | UUID | Primary key |
| document_id | UUID | Foreign key to documents |
| tenant_id | VARCHAR(128) | Tenant identifier |
| chunk_index | INTEGER | Position in document |
| content | TEXT | Chunk text |
| embedding | VECTOR(1536) | Vector embedding |
| metadata | JSON | Additional metadata |
| created_at | TIMESTAMP | Creation timestamp |
| updated_at | TIMESTAMP | Update timestamp |

## 🐛 Troubleshooting

### pgvector not installed

```sql
CREATE EXTENSION vector;
```

### S3 upload fails

Check AWS credentials and bucket permissions.

### Embedding generation fails

Verify AIML API key and model name.

### Database connection fails

Check PostgreSQL connection string and network access.

## 📝 License

MIT

## 🤝 Contributing

Contributions welcome! Please open an issue or PR.

---

Built with ❤️ using FastAPI, PostgreSQL, pgvector, and AIML API
