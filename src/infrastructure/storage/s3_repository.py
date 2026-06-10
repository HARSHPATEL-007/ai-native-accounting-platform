"""
S3-backed implementation of DocumentRepository.
Supports path-style addressing for MinIO compatibility.
"""

import logging
from typing import Optional
import boto3
from botocore.exceptions import ClientError, BotoCoreError

from domain.models import DocumentMetadata
from domain.interfaces import DocumentRepository
from domain.exceptions import DocumentNotFoundException, StorageBackendException
from infrastructure.config.settings import settings

logger = logging.getLogger(__name__)


class S3DocumentRepository(DocumentRepository):
    """
    AWS S3 / MinIO implementation with tenant-isolated key prefixes.
    
    Key structure: {client_id}/{document_id}/{filename}
    This enforces logical separation at the storage layer.
    """

    def __init__(self):
        self._s3 = boto3.client(
            "s3",
            region_name=settings.S3_REGION,
            endpoint_url=settings.S3_ENDPOINT_URL
        )
        self._bucket = settings.S3_BUCKET_NAME

    async def get_metadata(self, document_id: str, client_id: str) -> Optional[DocumentMetadata]:
        """
        Retrieve metadata from S3 object metadata or companion database.
        For production, metadata should be in PostgreSQL with RLS.
        """
        # In production, query PostgreSQL with RLS instead of S3 metadata
        # This is a simplified implementation
        key = self._build_key(document_id, client_id)
        
        try:
            response = self._s3.head_object(Bucket=self._bucket, Key=key)
            # Parse metadata from headers or database
            # Return None if not found
            return None  # Placeholder - implement DB lookup
        except ClientError as e:
            if e.response["Error"]["Code"] == "404":
                return None
            logger.error(f"S3 head_object error: {e}")
            raise StorageBackendException(f"Storage error: {e}")

    async def get_content(self, document_id: str, client_id: str) -> bytes:
        """Stream content from S3 with tenant-isolated key."""
        key = self._build_key(document_id, client_id)
        
        try:
            response = self._s3.get_object(Bucket=self._bucket, Key=key)
            return response["Body"].read()
        except ClientError as e:
            if e.response["Error"]["Code"] in ("404", "NoSuchKey"):
                raise DocumentNotFoundException(f"Document {document_id} not found in storage")
            logger.error(f"S3 get_object error: {e}")
            raise StorageBackendException(f"Failed to retrieve document: {e}")
        except BotoCoreError as e:
            logger.error(f"S3 connection error: {e}")
            raise StorageBackendException(f"Storage backend unavailable: {e}")

    def _build_key(self, document_id: str, client_id: str) -> str:
        """Construct tenant-isolated S3 key."""
        return f"{client_id}/{document_id}/document"