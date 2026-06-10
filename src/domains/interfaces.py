"""
Abstract interfaces (ports) defining contracts for infrastructure adapters.
Follows Dependency Inversion Principle - domain depends on abstractions.
"""

from abc import ABC, abstractmethod
from typing import Optional
from .models import DocumentMetadata, DownloadResult


class DocumentRepository(ABC):
    """
    Port for document storage backends.
    Implementations: S3Repository, LocalRepository, AzureBlobRepository
    """

    @abstractmethod
    async def get_metadata(self, document_id: str, client_id: str) -> Optional[DocumentMetadata]:
        """
        Retrieve document metadata by ID with tenant isolation.
        
        Args:
            document_id: Unique document identifier
            client_id: Tenant boundary for row-level security
            
        Returns:
            DocumentMetadata if found and accessible, None otherwise
        """
        pass

    @abstractmethod
    async def get_content(self, document_id: str, client_id: str) -> bytes:
        """
        Retrieve binary content by ID with tenant isolation.
        
        Args:
            document_id: Unique document identifier
            client_id: Tenant boundary for row-level security
            
        Returns:
            Raw bytes of the document
            
        Raises:
            DocumentNotFoundException: If document missing
            StorageBackendException: If storage layer fails
        """
        pass


class AuthValidator(ABC):
    """Port for authentication/authorization validation."""

    @abstractmethod
    def validate_access(
        self,
        user_access_level: str,
        required_access_level: str,
        user_client_id: str,
        document_client_id: str,
        owner_user_id: str,
        requesting_user_id: str
    ) -> bool:
        """
        Determine if access should be granted based on RBAC rules.
        
        Returns:
            True if access permitted, False otherwise
        """
        pass


class AuditLogger(ABC):
    """Port for immutable audit logging."""

    @abstractmethod
    async def log_download_attempt(
        self,
        document_id: str,
        user_id: str,
        client_id: str,
        success: bool,
        ip_address: str,
        user_agent: Optional[str],
        error_message: Optional[str] = None
    ) -> str:
        """
        Record download attempt with tamper-evident logging.
        
        Returns:
            audit_log_id: Unique identifier for this log entry
        """
        pass