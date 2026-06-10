"""
FastAPI dependency injection wiring.
Provides dependency overrides for testing.
"""

from fastapi import Request, HTTPException, Depends, status
from typing import Optional

from domain.models import AccessLevel
from application.services.download_service import DownloadService
from application.use_cases.download_file import DownloadFileUseCase
from infrastructure.storage.s3_repository import S3DocumentRepository
from infrastructure.storage.local_repository import LocalDocumentRepository
from infrastructure.security.auth_validator import RBACAuthValidator
from infrastructure.security.path_sanitizer import PathSanitizer
from infrastructure.logging.audit_logger import PostgreSQLAuditLogger
from infrastructure.config.settings import settings


# Singleton instances (in production, use proper DI container)
_repository = None
_auth_validator = None
_audit_logger = None
_download_service = None
_download_use_case = None


def get_repository():
    """Factory for document repository based on configuration."""
    global _repository
    if _repository is None:
        if settings.STORAGE_BACKEND == "s3":
            _repository = S3DocumentRepository()
        elif settings.STORAGE_BACKEND == "local":
            _repository = LocalDocumentRepository()
        else:
            raise ValueError(f"Unknown storage backend: {settings.STORAGE_BACKEND}")
    return _repository


def get_auth_validator():
    """Provide RBAC validator."""
    global _auth_validator
    if _auth_validator is None:
        _auth_validator = RBACAuthValidator()
    return _auth_validator


def get_audit_logger():
    """Provide audit logger."""
    global _audit_logger
    if _audit_logger is None:
        # In production, inject actual DB pool
        _audit_logger = PostgreSQLAuditLogger(db_pool=None)
    return _audit_logger


def get_download_service() -> DownloadService:
    """Wire domain service with infrastructure adapters."""
    global _download_service
    if _download_service is None:
        _download_service = DownloadService(
            repository=get_repository(),
            auth_validator=get_auth_validator(),
            audit_logger=get_audit_logger(),
            max_download_size_bytes=settings.MAX_DOWNLOAD_SIZE_MB * 1024 * 1024
        )
    return _download_service


def get_download_use_case() -> DownloadFileUseCase:
    """Provide use case with wired service."""
    global _download_use_case
    if _download_use_case is None:
        _download_use_case = DownloadFileUseCase(
            download_service=get_download_service()
        )
    return _download_use_case


async def get_current_user(request: Request) -> dict:
    """
    Extract authenticated user from JWT context.
    In production, validate JWT signature and claims.
    """
    # Mock implementation - replace with actual JWT validation
    auth_header = request.headers.get("authorization", "")
    
    # For demonstration, extract from custom headers or JWT
    user_id = request.headers.get("x-user-id")
    client_id = request.headers.get("x-client-id")
    access_level = request.headers.get("x-access-level", "read_own")
    
    if not user_id or not client_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authentication credentials"
        )
    
    return {
        "user_id": user_id,
        "client_id": client_id,
        "access_level": access_level,
        "ip_address": request.client.host if request.client else "unknown",
        "user_agent": request.headers.get("user-agent")
    }