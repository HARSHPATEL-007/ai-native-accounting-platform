"""
Core application service orchestrating the download workflow.
Implements the business logic for secure document retrieval.
"""

import logging
from typing import Optional
from domain.models import DownloadRequest, DownloadResult, AccessLevel
from domain.interfaces import DocumentRepository, AuthValidator, AuditLogger
from domain.exceptions import (
    DocumentNotFoundException,
    AccessDeniedException,
    IntegrityViolationException,
    StorageBackendException,
    InvalidRequestException
)

logger = logging.getLogger(__name__)


class DownloadService:
    """
    Orchestrates secure document download with defense in depth.
    
    Workflow:
        1. Validate request parameters
        2. Retrieve metadata (with tenant isolation)
        3. Authorize via RBAC
        4. Fetch content from storage
        5. Verify cryptographic integrity
        6. Record immutable audit log
        7. Return result
    """

    def __init__(
        self,
        repository: DocumentRepository,
        auth_validator: AuthValidator,
        audit_logger: AuditLogger,
        max_download_size_bytes: int = 100 * 1024 * 1024  # 100MB default
    ):
        self._repository = repository
        self._auth_validator = auth_validator
        self._audit_logger = audit_logger
        self._max_download_size_bytes = max_download_size_bytes

    async def execute(self, request: DownloadRequest) -> DownloadResult:
        """
        Execute secure download workflow.
        
        Args:
            request: Sanitized download request
            
        Returns:
            DownloadResult with content, metadata, and audit reference
            
        Raises:
            InvalidRequestException: If request fails validation
            DocumentNotFoundException: If document not found
            AccessDeniedException: If RBAC check fails
            IntegrityViolationException: If checksum mismatch (tampering)
            StorageBackendException: If storage unavailable
        """
        # Step 1: Validate request
        self._validate_request(request)
        
        # Step 2: Retrieve metadata with tenant isolation
        metadata = await self._fetch_metadata(request)
        
        # Step 3: RBAC authorization
        self._authorize(request, metadata)
        
        # Step 4: Fetch content
        content = await self._fetch_content(request, metadata)
        
        # Step 5: Verify integrity (cryptographic tamper detection)
        self._verify_integrity(content, metadata)
        
        # Step 6: Record immutable audit
        audit_log_id = await self._record_audit(request, metadata, success=True)
        
        logger.info(
            "Document downloaded successfully",
            extra={
                "document_id": request.document_id,
                "user_id": request.requesting_user_id,
                "client_id": request.requesting_client_id,
                "audit_log_id": audit_log_id,
                "size_bytes": len(content)
            }
        )
        
        return DownloadResult(
            content=content,
            metadata=metadata,
            audit_log_id=audit_log_id
        )

    def _validate_request(self, request: DownloadRequest) -> None:
        """Validate request invariants."""
        if not request.document_id or len(request.document_id) > 128:
            raise InvalidRequestException("Invalid document_id format")
        
        if not request.requesting_user_id:
            raise InvalidRequestException("Missing requesting_user_id")
        
        if not request.requesting_client_id:
            raise InvalidRequestException("Missing requesting_client_id")

    async def _fetch_metadata(self, request: DownloadRequest):
        """Retrieve metadata with tenant isolation enforced."""
        metadata = await self._repository.get_metadata(
            document_id=request.document_id,
            client_id=request.requesting_client_id
        )
        
        if metadata is None:
            # Log failed attempt before raising
            await self._record_audit(request, None, success=False, error="Document not found")
            raise DocumentNotFoundException(
                f"Document {request.document_id} not found or access denied"
            )
        
        # Size limit check
        if metadata.size_bytes > self._max_download_size_bytes:
            await self._record_audit(
                request, metadata, success=False, 
                error=f"File size {metadata.size_bytes} exceeds limit"
            )
            raise InvalidRequestException("File exceeds maximum download size")
            
        return metadata

    def _authorize(self, request: DownloadRequest, metadata) -> None:
        """Enforce RBAC with multi-tenant isolation."""
        has_access = self._auth_validator.validate_access(
            user_access_level=request.user_access_level.value,
            required_access_level=metadata.access_level.value,
            user_client_id=request.requesting_client_id,
            document_client_id=metadata.client_id,
            owner_user_id=metadata.owner_user_id,
            requesting_user_id=request.requesting_user_id
        )
        
        if not has_access:
            logger.warning(
                "Access denied",
                extra={
                    "document_id": request.document_id,
                    "user_id": request.requesting_user_id,
                    "required_level": metadata.access_level.value,
                    "user_level": request.user_access_level.value
                }
            )
            raise AccessDeniedException("Insufficient permissions to access this document")

    async def _fetch_content(self, request: DownloadRequest, metadata) -> bytes:
        """Fetch content from storage backend."""
        try:
            return await self._repository.get_content(
                document_id=request.document_id,
                client_id=request.requesting_client_id
            )
        except StorageBackendException:
            await self._record_audit(request, metadata, success=False, error="Storage backend failure")
            raise

    def _verify_integrity(self, content: bytes, metadata) -> None:
        """Verify SHA-256 checksum to detect tampering."""
        if not metadata.verify_integrity(content):
            logger.error(
                "Integrity check failed - possible tampering detected",
                extra={"document_id": metadata.document_id, "checksum": metadata.checksum_sha256}
            )
            raise IntegrityViolationException(
                "Document integrity verification failed. Possible tampering detected."
            )

    async def _record_audit(
        self,
        request: DownloadRequest,
        metadata: Optional,
        success: bool,
        error: Optional[str] = None
    ) -> str:
        """Record immutable audit log entry."""
        return await self._audit_logger.log_download_attempt(
            document_id=request.document_id,
            user_id=request.requesting_user_id,
            client_id=request.requesting_client_id,
            success=success,
            ip_address=request.ip_address,
            user_agent=request.user_agent,
            error_message=error
        )