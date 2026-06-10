"""
Application configuration with environment-based settings.
Uses pydantic-settings for validation and type safety.
"""

from pydantic_settings import BaseSettings
from pydantic import Field, validator
from typing import Optional


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Service
    APP_NAME: str = Field(default="file-download-service", description="Service identifier")
    DEBUG: bool = Field(default=False, description="Debug mode flag")
    
    # Storage
    STORAGE_BACKEND: str = Field(default="s3", description="Storage backend: s3, local, azure")
    S3_BUCKET_NAME: Optional[str] = Field(default=None, description="S3 bucket for documents")
    S3_REGION: str = Field(default="us-east-1", description="AWS region")
    S3_ENDPOINT_URL: Optional[str] = Field(default=None, description="Custom S3 endpoint (MinIO, etc.)")
    LOCAL_STORAGE_PATH: str = Field(default="/tmp/documents", description="Local filesystem path")
    
    # Security
    MAX_DOWNLOAD_SIZE_MB: int = Field(default=100, description="Maximum file download size")
    ENABLE_AUDIT_LOG: bool = Field(default=True, description="Enable immutable audit logging")
    AUDIT_LOG_TABLE: str = Field(default="audit_logs", description="PostgreSQL audit table")
    
    # Database (for metadata and audit)
    DATABASE_URL: str = Field(
        default="postgresql://user:pass@localhost:5432/accounting",
        description="PostgreSQL connection string"
    )
    
    # Rate Limiting
    RATE_LIMIT_REQUESTS_PER_MINUTE: int = Field(default=60, description="Requests per minute per user")
    
    @validator('MAX_DOWNLOAD_SIZE_MB')
    def validate_max_size(cls, v):
        if v < 1 or v > 1024:
            raise ValueError("MAX_DOWNLOAD_SIZE_MB must be between 1 and 1024")
        return v

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True


# Singleton instance
settings = Settings()