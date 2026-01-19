"""
Script to inspect the existing database schema for documents and document_chunks tables.
"""
import os
from sqlalchemy import create_engine, inspect, text
from dotenv import load_dotenv

load_dotenv()

def inspect_database_schema():
    """Inspect the documents and document_chunks tables."""
    
    postgres_url = os.getenv("POSTGRES_URL")
    if not postgres_url:
        print("❌ POSTGRES_URL not found in .env file")
        return
    
    print(f"🔗 Connecting to database...")
    engine = create_engine(postgres_url)
    inspector = inspect(engine)
    
    # Check if pgvector extension is installed
    print("\n" + "="*80)
    print("🔍 Checking pgvector extension...")
    print("="*80)
    
    with engine.connect() as conn:
        result = conn.execute(text(
            "SELECT * FROM pg_extension WHERE extname = 'vector';"
        ))
        pgvector_installed = result.fetchone() is not None
        
        if pgvector_installed:
            print("✅ pgvector extension is installed")
        else:
            print("❌ pgvector extension is NOT installed")
            print("   Run: CREATE EXTENSION vector;")
    
    # Inspect documents table
    print("\n" + "="*80)
    print("📄 DOCUMENTS TABLE SCHEMA")
    print("="*80)
    
    if 'documents' in inspector.get_table_names():
        columns = inspector.get_columns('documents')
        print(f"\n✅ Table 'documents' exists with {len(columns)} columns:\n")
        
        for col in columns:
            nullable = "NULL" if col['nullable'] else "NOT NULL"
            default = f" DEFAULT {col['default']}" if col['default'] else ""
            print(f"  • {col['name']:<25} {str(col['type']):<20} {nullable}{default}")
        
        # Check indexes
        indexes = inspector.get_indexes('documents')
        if indexes:
            print(f"\n📊 Indexes ({len(indexes)}):")
            for idx in indexes:
                print(f"  • {idx['name']}: {idx['column_names']}")
        
        # Check foreign keys
        fks = inspector.get_foreign_keys('documents')
        if fks:
            print(f"\n🔗 Foreign Keys ({len(fks)}):")
            for fk in fks:
                print(f"  • {fk['name']}: {fk['constrained_columns']} -> {fk['referred_table']}.{fk['referred_columns']}")
    else:
        print("❌ Table 'documents' does NOT exist")
    
    # Inspect document_chunks table
    print("\n" + "="*80)
    print("📦 DOCUMENT_CHUNKS TABLE SCHEMA")
    print("="*80)
    
    if 'document_chunks' in inspector.get_table_names():
        columns = inspector.get_columns('document_chunks')
        print(f"\n✅ Table 'document_chunks' exists with {len(columns)} columns:\n")
        
        for col in columns:
            nullable = "NULL" if col['nullable'] else "NOT NULL"
            default = f" DEFAULT {col['default']}" if col['default'] else ""
            print(f"  • {col['name']:<25} {str(col['type']):<20} {nullable}{default}")
        
        # Check indexes
        indexes = inspector.get_indexes('document_chunks')
        if indexes:
            print(f"\n📊 Indexes ({len(indexes)}):")
            for idx in indexes:
                print(f"  • {idx['name']}: {idx['column_names']}")
        
        # Check foreign keys
        fks = inspector.get_foreign_keys('document_chunks')
        if fks:
            print(f"\n🔗 Foreign Keys ({len(fks)}):")
            for fk in fks:
                print(f"  • {fk['name']}: {fk['constrained_columns']} -> {fk['referred_table']}.{fk['referred_columns']}")
    else:
        print("❌ Table 'document_chunks' does NOT exist")
    
    # Sample data count
    print("\n" + "="*80)
    print("📊 DATA COUNTS")
    print("="*80)
    
    with engine.connect() as conn:
        if 'documents' in inspector.get_table_names():
            result = conn.execute(text("SELECT COUNT(*) FROM documents"))
            count = result.scalar()
            print(f"\n📄 Documents: {count} rows")
        
        if 'document_chunks' in inspector.get_table_names():
            result = conn.execute(text("SELECT COUNT(*) FROM document_chunks"))
            count = result.scalar()
            print(f"📦 Document Chunks: {count} rows")
    
    print("\n" + "="*80)
    print("✅ Schema inspection complete!")
    print("="*80 + "\n")
    
    engine.dispose()


if __name__ == "__main__":
    inspect_database_schema()
