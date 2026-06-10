"""
Unit tests for DownloadService core logic.
"""

import pytest
from datetime import datetime

from domain.models import DownloadRequest, AccessLevel, DocumentType
from domain.exceptions import (
    DocumentNotFoundException,
    AccessDeniedException,
    IntegrityViolationException,
    InvalidRequestException
)


class TestDownloadService:
    """Test suite for secure download workflow."""

    @pytest.mark.asyncio
    async def test_successful_download(self, download_service, mock_repository, sample_metadata):
        """Test happy path download."""
        # Arrange
        mock_repository.get_metadata.return_value = sample_metadata
        mock_repository.get_content.return_value = b"PDF content"
        
        request = DownloadRequest(
            document_id="doc-123",
            requesting_user_id="user-789",
            requesting_client_id="client-456",
            user_access_level=AccessLevel.READ_OWN,
            requested_at=datetime.utcnow(),
            ip_address="192.168.1.1"
        )
        
        # Act
        result = await download_service.execute(request)
        
        # Assert
        assert result.content == b"PDF content"
        assert result.metadata == sample_metadata
        assert result.audit_log_id == "audit_test_123"
        mock_repository.get_metadata.assert_called_once_with("doc-123", "client-456")
        mock_repository.get_content.assert_called_once_with("doc-123", "client-456")

    @pytest.mark.asyncio
    async def test_document_not_found(self, download_service, mock_repository):
        """Test 404 handling with audit logging."""
        mock_repository.get_metadata.return_value = None
        
        request = DownloadRequest(
            document_id="missing-doc",
            requesting_user_id="user-1",
            requesting_client_id="client-1",
            user_access_level=AccessLevel.READ_OWN,
            requested_at=datetime.utcnow(),
            ip_address="10.0.0.1"
        )
        
        with pytest.raises(DocumentNotFoundException):
            await download_service.execute(request)

    @pytest.mark.asyncio
    async def test_access_denied(self, download_service, mock_repository, mock_auth_validator, sample_metadata):
        """Test RBAC denial."""
        mock_repository.get_metadata.return_value = sample_metadata
        mock_auth_validator.validate_access.return_value = False
        
        request = DownloadRequest(
            document_id="doc-123",
            requesting_user_id="user-999",  # Different owner
            requesting_client_id="client-456",
            user_access_level=AccessLevel.READ_OWN,
            requested_at=datetime.utcnow(),
            ip_address="10.0.0.1"
        )
        
        with pytest.raises(AccessDeniedException):
            await download_service.execute(request)

    @pytest.mark.asyncio
    async def test_integrity_violation(self, download_service, mock_repository, sample_metadata):
        """Test checksum mismatch detection."""
        mock_repository.get_metadata.return_value = sample_metadata
        mock_repository.get_content.return_value = b"tampered content"
        
        request = DownloadRequest(
            document_id="doc-123",
            requesting_user_id="user-789",
            requesting_client_id="client-456",
            user_access_level=AccessLevel.READ_OWN,
            requested_at=datetime.utcnow(),
            ip_address="10.0.0.1"
        )
        
        with pytest.raises(IntegrityViolationException):
            await download_service.execute(request)

    @pytest.mark.asyncio
    async def test_invalid_request_empty_document_id(self, download_service):
        """Test input validation."""
        request = DownloadRequest(
            document_id="",
            requesting_user_id="user-1",
            requesting_client_id="client-1",
            user_access_level=AccessLevel.READ_OWN,
            requested_at=datetime.utcnow(),
            ip_address="10.0.0.1"
        )
        
        with pytest.raises(InvalidRequestException):
            await download_service.execute(request)

    @pytest.mark.asyncio
    async def test_file_size_limit(self, download_service, mock_repository):
        """Test maximum download size enforcement."""
        oversized_metadata = DocumentMetadata(
            document_id="doc-big",
            client_id="client-1",
            document_type=DocumentType.GENERAL,
            filename="large.bin",
            content_type="application/octet-stream",
            size_bytes=20 * 1024 * 1024,  # 20MB > 10MB limit
            checksum_sha256="b" * 64,
            created_at=datetime.utcnow(),
            access_level=AccessLevel.READ_OWN,
            owner_user_id="user-1"
        )
        mock_repository.get_metadata.return_value = oversized_metadata
        
        request = DownloadRequest(
            document_id="doc-big",
            requesting_user_id="user-1",
            requesting_client_id="client-1",
            user_access_level=AccessLevel.READ_OWN,
            requested_at=datetime.utcnow(),
            ip_address="10.0.0.1"
        )
        
        with pytest.raises(InvalidRequestException, match="exceeds maximum"):
            await download_service.execute(request)