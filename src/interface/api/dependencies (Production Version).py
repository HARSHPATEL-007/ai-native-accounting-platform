"""
Production dependency injection with JWT and PostgreSQL.
"""

from fastapi import Request, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from domain.models import AccessLevel
from application.services.download_service import DownloadService
from application.use_cases.download_file import DownloadFileUseCase
from infrastructure.storage.s3_repository import S3DocumentRepository
from infrastructure.storage.postgres_repository import PostgresDocumentRepository
from infrastructure.security.auth_validator import RBACAuthValidator
from infrastructure.logging.audit_logger import PostgreSQLAuditLogger
from infrastructure.auth.jwt_validator import JWTValidator
from infrastructure.db.connection import init_pool, close_pool
from infrastructure.config.settings import settings

security = HTTPBearer(auto_error=False)


async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> dict:
    """
    Extract and validate JWT from Authorization header.
    """
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authorization header",
            headers={"WWW-Authenticate": "Bearer"}
        )
    
    try:
        payload = JWTValidator.validate(credentials.credentials)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid token: {str(e)}"
        )
    
    # MFA check for sensitive document types (optional enhancement)
    sensitive_types = ["tax_audit", "esop_valuation", "bank_statement"]
    doc_type = request.query_params.get("document_type")
    if doc_type in sensitive_types and not JWTValidator.require_mfa(payload):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="MFA required for this document type"
        )
    
    return {
        "user_id": payload["user_id"],
        "client_id": payload["client_id"],
        "access_level": payload["access_level"],
        "ip_address": request.client.host if request.client else "unknown",
        "user_agent": request.headers.get("user-agent")
    }


# Singleton wiring
_repository = None
_auth_validator = None
_audit_logger = None
_download_service = None
_download_use_case = None


def get_repository():
    global _repository
    if _repository is None:
        if settings.STORAGE_BACKEND == "s3":
            s3 = S3DocumentRepository()
            _repository = PostgresDocumentRepository(s3_repository=s3)
        else:
            from infrastructure.storage.local_repository import LocalDocumentRepository
            _repository = LocalDocumentRepository()
    return _repository


def get_auth_validator():
    global _auth_validator
    if _auth_validator is None:
        _auth_validator = RBACAuthValidator()
    return _auth_validator


def get_audit_logger():
    global _audit_logger
    if _audit_logger is None:
        _audit_logger = PostgreSQLAuditLogger()
    return _audit_logger


def get_download_service() -> DownloadService:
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
    global _download_use_case
    if _download_use_case is None:
        _download_use_case = DownloadFileUseCase(
            download_service=get_download_service()
        )
    return _download_use_case