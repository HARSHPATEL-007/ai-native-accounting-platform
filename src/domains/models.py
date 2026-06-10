"""
Domain models for the file download service.
Defines core business entities independent of infrastructure.
"""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Optional
import hashlib


class DocumentType(str, Enum):
    """Supported financial document types for download."""
    CMA_REPORT = "cma_report"
    GST_FILING = "gst_filing"
    TAX_AUDIT = "tax_audit"
    LEDGER_EXPORT = "ledger_export"
    ESOP_VALUATION = "esop_valuation"
    INVOICE = "invoice"
    BANK_STATEMENT = "bank_statement"
    GENERAL = "general"


class AccessLevel(str, Enum):
    """RBAC access levels for document retrieval."""
    READ_OWN = "read_own"
    READ_CLIENT = "read_client"
    READ_FIRM = "read_firm"
    ADMIN = "admin"


@dataclass(frozen=True)
class DocumentMetadata:
    """
    Immutable metadata for a downloadable document.
    
    Attributes:
        document_id: Unique identifier (UUID v4)
        client_id: Tenant/client isolation boundary
        document_type: Classification for routing and audit
        filename: Original filename with extension
        content_type: MIME type for HTTP response
        size_bytes: File size for validation and headers
        checksum_sha256: Integrity verification hash
        created_at: Document generation timestamp
        access_level: Required RBAC level
        owner_user_id: User who generated/uploaded the document
    """
    document_id: str
    client_id: str
    document_type: DocumentType
    filename: str
    content_type: str
    size_bytes: int
    checksum_sha256: str
    created_at: datetime
    access_level: AccessLevel
    owner_user_id: str

    def __post_init__(self):
        """Validate invariants after construction."""
        if self.size_bytes < 0:
            raise ValueError("size_bytes cannot be negative")
        if not self.checksum_sha256 or len(self.checksum_sha256) != 64:
            raise ValueError("checksum_sha256 must be a valid SHA-256 hex string")
        if len(self.filename) > 255:
            raise ValueError("filename exceeds 255 characters")

    def verify_integrity(self, content: bytes) -> bool:
        """Verify content against stored checksum."""
        computed = hashlib.sha256(content).hexdigest()
        return computed == self.checksum_sha256


@dataclass(frozen=True)
class DownloadRequest:
    """
    Sanitized download request from an authenticated user.
    
    Attributes:
        document_id: Target document identifier
        requesting_user_id: Authenticated user principal
        requesting_client_id: Tenant from JWT context
        user_access_level: Effective RBAC level
        requested_at: Request timestamp for audit
        ip_address: Source IP for security logging
        user_agent: Client identifier
    """
    document_id: str
    requesting_user_id: str
    requesting_client_id: str
    user_access_level: AccessLevel
    requested_at: datetime
    ip_address: str
    user_agent: Optional[str] = None


@dataclass(frozen=True)
class DownloadResult:
    """
    Result of a successful download operation.
    
    Attributes:
        content: Binary document content
        metadata: Document metadata for response headers
        audit_log_id: Reference to immutable audit record
    """
    content: bytes
    metadata: DocumentMetadata
    audit_log_id: str