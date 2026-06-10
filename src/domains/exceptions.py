"""
Domain-specific exceptions with semantic meaning for error handling.
All exceptions inherit from DownloadServiceException for centralized handling.
"""


class DownloadServiceException(Exception):
    """Base exception for all download service errors."""
    pass


class DocumentNotFoundException(DownloadServiceException):
    """Raised when requested document does not exist or is inaccessible."""
    pass


class AccessDeniedException(DownloadServiceException):
    """Raised when user lacks required RBAC permissions."""
    pass


class IntegrityViolationException(DownloadServiceException):
    """Raised when checksum verification fails (tampering detected)."""
    pass


class StorageBackendException(DownloadServiceException):
    """Raised when underlying storage (S3, local, etc.) fails."""
    pass


class InvalidRequestException(DownloadServiceException):
    """Raised when request parameters fail validation."""
    pass


class RateLimitExceededException(DownloadServiceException):
    """Raised when download rate limit is exceeded."""
    pass