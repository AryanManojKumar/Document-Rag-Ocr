"""
Database connection and session management.
"""
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from contextlib import contextmanager
from typing import Generator

from config import settings

# Create SQLAlchemy engine
engine = create_engine(
    settings.postgres_url,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
    echo=False  # Set to True for SQL query logging
)

# Create SessionLocal class
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create Base class for models
Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    """
    Dependency function for FastAPI to get database session.
    
    Usage:
        @app.get("/endpoint")
        def endpoint(db: Session = Depends(get_db)):
            ...
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def get_db_context():
    """
    Context manager for database session.
    
    Usage:
        with get_db_context() as db:
            db.query(...)
    """
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def init_db():
    """Initialize database - create tables if they don't exist."""
    # Import all models here to ensure they're registered
    from models import Document, DocumentChunk
    
    # Create tables (only creates if they don't exist)
    Base.metadata.create_all(bind=engine)
    print("✅ Database initialized successfully")


def check_pgvector_extension():
    """Check if pgvector extension is installed."""
    from sqlalchemy import text
    
    with engine.connect() as conn:
        result = conn.execute(text(
            "SELECT * FROM pg_extension WHERE extname = 'vector';"
        ))
        if result.fetchone():
            print("✅ pgvector extension is installed")
            return True
        else:
            print("❌ pgvector extension is NOT installed")
            print("   Run: CREATE EXTENSION vector;")
            return False
