"""
FastAPI application for RAG system with PDF upload and question answering.
"""
from fastapi import FastAPI, UploadFile, File, Form, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Optional, List
import uuid
from datetime import datetime
from pathlib import Path

from config import settings
from database import get_db, init_db, check_pgvector_extension
from models import Document, DocumentChunk
from s3_service import s3_service
from chunker import extract_text_from_upload, chunk_text
from vector_store import vector_store
from rag_service import rag_service


# Pydantic models for API
class QueryRequest(BaseModel):
    """Request model for RAG query."""
    question: str = Field(..., description="Question to ask")
    tenant_id: str = Field(default=settings.default_tenant_id, description="Tenant ID")
    top_k: Optional[int] = Field(default=None, description="Number of chunks to retrieve")
    document_id: Optional[str] = Field(default=None, description="Optional document ID to search within")


class QueryResponse(BaseModel):
    """Response model for RAG query."""
    answer: str
    sources: List[dict]
    metadata: dict


class DocumentResponse(BaseModel):
    """Response model for document."""
    id: str
    tenant_id: str
    title: Optional[str]
    filename: Optional[str]
    s3_url: Optional[str]
    file_size_bytes: Optional[int]
    total_chunks: Optional[int]
    status: Optional[str]
    created_at: datetime


# Create FastAPI app
app = FastAPI(
    title="RAG System API",
    description="PDF upload and question answering using RAG",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Adjust in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup_event():
    """Initialize database on startup."""
    print("🚀 Starting RAG System API...")
    print(f"   Database: {settings.postgres_url[:50]}...")
    print(f"   S3 Bucket: {settings.s3_bucket_name}")
    print(f"   Embedding Model: {settings.embedding_model}")
    print(f"   LLM Model: {settings.llm_model}")
    
    # Check pgvector
    check_pgvector_extension()
    
    print("✅ RAG System API ready!")


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "RAG System API",
        "version": "1.0.0",
        "endpoints": {
            "upload": "POST /upload",
            "query": "POST /query",
            "documents": "GET /documents",
            "document": "GET /documents/{id}",
            "delete": "DELETE /documents/{id}",
            "download": "GET /documents/{id}/download"
        }
    }


@app.get("/ui", response_class=HTMLResponse)
async def frontend():
    """Serve the frontend interface."""
    frontend_path = Path(__file__).parent / "frontend.html"
    if frontend_path.exists():
        return FileResponse(frontend_path)
    else:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Frontend file not found"
        )


@app.post("/upload", response_model=DocumentResponse)
async def upload_document(
    file: UploadFile = File(...),
    tenant_id: str = Form(default=settings.default_tenant_id),
    title: Optional[str] = Form(default=None),
    db: Session = Depends(get_db)
):
    """
    Upload a PDF document, extract text, chunk, embed, and store in database.
    
    Args:
        file: PDF file to upload
        tenant_id: Tenant ID for multi-tenancy
        title: Optional title for the document
        db: Database session
    
    Returns:
        Document metadata
    """
    print(f"\n{'='*80}")
    print(f"📤 Upload Request")
    print(f"{'='*80}")
    print(f"   File: {file.filename}")
    print(f"   Tenant: {tenant_id}")
    print(f"   Title: {title or file.filename}")
    
    # Validate file type
    if not file.filename.lower().endswith(('.pdf', '.docx', '.txt', '.json', '.csv')):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF, DOCX, TXT, JSON, and CSV files are supported"
        )
    
    try:
        # Step 1: Upload to S3
        print("\n📦 Step 1: Uploading to S3...")
        file_content = await file.read()
        file_size = len(file_content)
        
        s3_url, s3_key = s3_service.upload_file(
            file_content=file_content,
            filename=file.filename,
            tenant_id=tenant_id
        )
        
        # Step 2: Create document record
        print("\n💾 Step 2: Creating document record...")
        document = Document(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            title=title or file.filename,
            filename=file.filename,
            s3_url=s3_url,
            s3_key=s3_key,
            file_size_bytes=file_size,
            status="processing",
            doc_metadata={}
        )
        db.add(document)
        db.commit()
        db.refresh(document)
        
        print(f"✅ Document created: {document.id}")
        
        # Step 3: Extract text
        print("\n📄 Step 3: Extracting text...")
        # Reset file pointer
        await file.seek(0)
        text, extraction_metadata = await extract_text_from_upload(file)
        
        print(f"✅ Extracted {len(text)} characters")
        if extraction_metadata.get("ocr_used"):
            print("   🔍 OCR was used for text extraction")
        
        # Step 4: Chunk text
        print("\n✂️ Step 4: Chunking text...")
        chunks = chunk_text(
            text=text,
            chunk_size=settings.chunk_size,
            overlap=settings.chunk_overlap
        )
        
        print(f"✅ Created {len(chunks)} chunks")
        
        # Validate chunks
        if len(chunks) == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No text could be extracted from the document. The file may be empty, corrupted, or contain only images without OCR-readable text."
            )
        
        # Step 5: Generate embeddings and store
        print("\n🧠 Step 5: Generating embeddings and storing...")
        await vector_store.store_chunks(
            db=db,
            document_id=document.id,
            chunks=chunks,
            tenant_id=tenant_id,
            metadata={"filename": file.filename}
        )
        
        # Step 6: Update document status
        print("\n✅ Step 6: Finalizing...")
        document.total_chunks = len(chunks)
        document.status = "completed"
        document.doc_metadata = {
            "ocr_used": extraction_metadata.get("ocr_used", False)
        }
        db.commit()
        db.refresh(document)
        
        print(f"\n{'='*80}")
        print(f"✅ Upload Complete!")
        print(f"{'='*80}")
        print(f"   Document ID: {document.id}")
        print(f"   Chunks: {document.total_chunks}")
        print(f"   S3 URL: {s3_url}")
        print(f"{'='*80}\n")
        
        return DocumentResponse(
            id=str(document.id),
            tenant_id=document.tenant_id,
            title=document.title,
            filename=document.filename,
            s3_url=document.s3_url,
            file_size_bytes=document.file_size_bytes,
            total_chunks=document.total_chunks,
            status=document.status,
            created_at=document.created_at
        )
        
    except Exception as e:
        # Update document status to failed if it was created
        if 'document' in locals():
            document.status = "failed"
            document.doc_metadata = {"error": str(e)}
            db.commit()
        
        print(f"\n❌ Upload failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Upload failed: {str(e)}"
        )


@app.post("/query", response_model=QueryResponse)
async def query_documents(
    request: QueryRequest,
    db: Session = Depends(get_db)
):
    """
    Ask a question and get an answer using RAG.
    
    Args:
        request: Query request with question and parameters
        db: Database session
    
    Returns:
        Answer with sources
    """
    print(f"\n{'='*80}")
    print(f"❓ Query Request")
    print(f"{'='*80}")
    print(f"   Question: {request.question}")
    print(f"   Tenant: {request.tenant_id}")
    print(f"   Top-K: {request.top_k or settings.rag_top_k}")
    
    try:
        document_id = uuid.UUID(request.document_id) if request.document_id else None
        
        result = await rag_service.query(
            db=db,
            question=request.question,
            tenant_id=request.tenant_id,
            top_k=request.top_k,
            document_id=document_id
        )
        
        print(f"\n{'='*80}")
        print(f"✅ Query Complete!")
        print(f"{'='*80}")
        print(f"   Answer: {result['answer'][:100]}...")
        print(f"   Sources: {len(result['sources'])}")
        print(f"{'='*80}\n")
        
        return QueryResponse(**result)
        
    except Exception as e:
        print(f"\n❌ Query failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Query failed: {str(e)}"
        )


@app.get("/documents", response_model=List[DocumentResponse])
async def list_documents(
    tenant_id: str = settings.default_tenant_id,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """
    List all documents for a tenant.
    
    Args:
        tenant_id: Tenant ID
        limit: Maximum number of documents to return
        db: Database session
    
    Returns:
        List of documents
    """
    documents = db.query(Document).filter(
        Document.tenant_id == tenant_id
    ).order_by(Document.created_at.desc()).limit(limit).all()
    
    return [
        DocumentResponse(
            id=str(doc.id),
            tenant_id=doc.tenant_id,
            title=doc.title,
            filename=doc.filename,
            s3_url=doc.s3_url,
            file_size_bytes=doc.file_size_bytes,
            total_chunks=doc.total_chunks,
            status=doc.status,
            created_at=doc.created_at
        )
        for doc in documents
    ]


@app.get("/documents/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: str,
    db: Session = Depends(get_db)
):
    """
    Get a specific document by ID.
    
    Args:
        document_id: Document ID
        db: Database session
    
    Returns:
        Document metadata
    """
    document = db.query(Document).filter(
        Document.id == uuid.UUID(document_id)
    ).first()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    return DocumentResponse(
        id=str(document.id),
        tenant_id=document.tenant_id,
        title=document.title,
        filename=document.filename,
        s3_url=document.s3_url,
        file_size_bytes=document.file_size_bytes,
        total_chunks=document.total_chunks,
        status=document.status,
        created_at=document.created_at
    )


@app.delete("/documents/{document_id}")
async def delete_document(
    document_id: str,
    db: Session = Depends(get_db)
):
    """
    Delete a document and all its chunks.
    
    Args:
        document_id: Document ID
        db: Database session
    
    Returns:
        Success message
    """
    document = db.query(Document).filter(
        Document.id == uuid.UUID(document_id)
    ).first()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    # Delete from S3
    if document.s3_key:
        s3_service.delete_file(document.s3_key)
    
    # Delete from database (cascades to chunks)
    db.delete(document)
    db.commit()
    
    print(f"🗑️ Deleted document: {document_id}")
    
    return {
        "message": "Document deleted successfully",
        "document_id": document_id
    }


@app.get("/documents/{document_id}/download")
async def download_document(
    document_id: str,
    db: Session = Depends(get_db)
):
    """
    Get a presigned URL for downloading a document.
    
    Args:
        document_id: Document ID
        db: Database session
    
    Returns:
        Presigned URL
    """
    document = db.query(Document).filter(
        Document.id == uuid.UUID(document_id)
    ).first()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    if not document.s3_key:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document file not found in S3"
        )
    
    presigned_url = s3_service.generate_presigned_url(document.s3_key)
    
    if not presigned_url:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate download URL"
        )
    
    return {
        "download_url": presigned_url,
        "filename": document.filename,
        "expires_in": 3600  # 1 hour
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=True
    )
