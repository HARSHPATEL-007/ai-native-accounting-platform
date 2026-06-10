"""
Pytest configuration and shared fixtures.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock

from domain.models import DocumentMetadata, DocumentType, AccessLevel
from domain.interfaces import DocumentRepository, AuthValidator, AuditLogger
from application.services.download_service import DownloadService
from application.use_cases.download_file import DownloadFileUseCase


@pytest.fixture
def mock_repository():
    """Mock document repository."""
    return AsyncMock(spec=DocumentRepository)


@pytest.fixture
def mock_auth_validator():
    """Mock auth validator."""
    validator = MagicMock(spec=AuthValidator)
    validator.validate_access.return_value = True
    return validator


@pytest.fixture
def mock_audit_logger():
    """Mock audit logger."""
    logger = AsyncMock(spec=AuditLogger)
    logger.log_download_attempt.return_value = "audit_test_123"
    return logger


@pytest.fixture
def sample_metadata():
    """Sample document metadata for testing."""
    return DocumentMetadata(
        document_id="doc-123",
        client_id="client-456",
        document_type=DocumentType.CMA_REPORT,
        filename="cma_report_2024.pdf",
        content_type="application/pdf",
        size_bytes=1024,
        checksum_sha256="a" * 64,
        created_at="2024-01-01T00:00:00",
        access_level=AccessLevel.READ_OWN,
        owner_user_id="user-789"
    )


@pytest.fixture
def download_service(mock_repository, mock_auth_validator, mock_audit_logger):
    """Wired download service with mocks."""
    return DownloadService(
        repository=mock_repository,
        auth_validator=mock_auth_validator,
        audit_logger=mock_audit_logger,
        max_download_size_bytes=10 * 1024 * 1024
    )


@pytest.fixture
def download_use_case(download_service):
    """Wired use case."""
    return DownloadFileUseCase(download_service=download_service)