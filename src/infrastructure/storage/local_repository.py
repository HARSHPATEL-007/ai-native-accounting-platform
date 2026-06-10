"""
Local filesystem repository for development/testing.
Includes path traversal protection.
"""

import os
import logging
from typing import Optional
from pathlib import Path

from domain.models import DocumentMetadata
from domain.interfaces import DocumentRepository
from domain.exceptions import DocumentNotFoundException, StorageBackendException
from infrastructure.config.settings import settings

logger = logging.getLogger(__name__)


class LocalDocumentRepository(DocumentRepository):
    """
    Local filesystem storage with path traversal protection.
    NOT for production use - intended for local development only.
    """

    def __init__(self, base_path: Optional[str] = None):
        self._base_path = Path(base_path or settings.LOCAL_STORAGE_PATH).resolve()
        # Ensure base path exists
        self._base_path.mkdir(parents=True, exist_ok=True)

    async def get_metadata(self, document_id: str, client_id: str) -> Optional[DocumentMetadata]:
        # In real implementation, query metadata from SQLite/PostgreSQL
        # For local dev, we could read from a companion JSON file
        return None  # Placeholder

    async def get_content(self, document_id: str, client_id: str) -> bytes:
        """Read file with path traversal protection."""
        file_path = self._resolve_path(document_id, client_id)
        
        if not file_path.exists():
            raise DocumentNotFoundException(f"Document {document_id} not found")
        
        try:
            return file_path.read_bytes()
        except OSError as e:
            logger.error(f"File read error: {e}")
            raise StorageBackendException(f"Failed to read file: {e}")

    def _resolve_path(self, document_id: str, client_id: str) -> Path:
        """
        Resolve file path with strict path traversal protection.
        
        Raises:
            StorageBackendException: If path escapes base directory
        """
        # Sanitize inputs
        safe_client_id = Path(client_id).name
        safe_document_id = Path(document_id).name
        
        target_path = self._base_path / safe_client_id / safe_document_id / "document"
        resolved = target_path.resolve()
        
        # Path traversal check: ensure resolved path is within base path
        try:
            resolved.relative_to(self._base_path)
        except ValueError:
            logger.critical(
                f"Path traversal attempt detected: {target_path}",
                extra={"client_id": client_id, "document_id": document_id}
            )
            raise StorageBackendException("Invalid path - security violation detected")
        
        return resolved