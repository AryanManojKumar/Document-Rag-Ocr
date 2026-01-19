"""
Configuration management for RAG system using Pydantic Settings.
"""
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Database Configuration
    postgres_url: str = Field(..., alias="POSTGRES_URL")
    
    # AIML API Configuration
    aiml_api_key: str = Field(..., alias="AIML_API_KEY")
    aiml_base_url: str = Field(
        default="https://api.aimlapi.com/v1",
        alias="AIML_BASE_URL"
    )
    
    # Embedding Configuration
    embedding_provider: str = Field(default="openai", alias="EMBEDDING_PROVIDER")
    embedding_model: str = Field(
        default="text-embedding-3-small",
        alias="EMBEDDING_MODEL"
    )
    embedding_dimension: int = Field(default=1536, alias="EMBEDDING_DIMENSION")
    
    # LLM Configuration
    llm_model: str = Field(default="gpt-4o-mini", alias="LLM_MODEL")
    llm_temperature: float = Field(default=0.7, alias="LLM_TEMPERATURE")
    llm_max_tokens: int = Field(default=1000, alias="LLM_MAX_TOKENS")
    
    # AWS S3 Configuration
    aws_access_key_id: str = Field(..., alias="AWS_ACCESS_KEY_ID")
    aws_secret_access_key: str = Field(..., alias="AWS_SECRET_ACCESS_KEY")
    aws_region: str = Field(..., alias="AWS_REGION")
    s3_bucket_name: str = Field(..., alias="S3_BUCKET_NAME")
    s3_folder_prefix: str = Field(default="UserUploads", alias="S3_FOLDER_PREFIX")
    
    # Chunking Configuration
    chunk_size: int = Field(default=350, alias="CHUNK_SIZE")
    chunk_overlap: int = Field(default=50, alias="CHUNK_OVERLAP")
    
    # OCR Configuration
    ocr_enabled: bool = Field(default=True, alias="OCR_ENABLED")
    ocr_provider: str = Field(default="aiml", alias="OCR_PROVIDER")
    ocr_language: str = Field(default="en", alias="OCR_LANGUAGE")
    ocr_min_text_threshold: int = Field(default=100, alias="OCR_MIN_TEXT_THRESHOLD")
    
    # RAG Configuration
    rag_top_k: int = Field(default=5, alias="RAG_TOP_K")
    default_tenant_id: str = Field(default="default", alias="DEFAULT_TENANT_ID")
    
    # API Configuration
    api_host: str = Field(default="0.0.0.0", alias="API_HOST")
    api_port: int = Field(default=8000, alias="API_PORT")
    
    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "allow"


# Global settings instance
settings = Settings()
