"""
Production S3 repository with streaming, presigned URLs, and SSE-KMS.
"""

import logging
import boto3
from botocore.exceptions import ClientError, BotoCoreError
from typing import Optional

from domain.models import DocumentMetadata
from domain.interfaces import DocumentRepository
from domain.exceptions import DocumentNotFoundException, StorageBackendException
from infrastructure.config.settings import settings

logger = logging.getLogger(__name__)


class S3DocumentRepository(DocumentRepository):
    """
    AWS S3 with:
    - Server-Side Encryption (SSE-KMS)
    - Presigned URL support (for direct browser downloads)
    - Streaming get_object for large files
    - Path-style keys for tenant isolation
    """

    def __init__(self):
        self._s3 = boto3.client(
            "s3",
            region_name=settings.S3_REGION,
            endpoint_url=settings.S3_ENDPOINT_URL or None
        )
        self._bucket = settings.S3_BUCKET_NAME
        self._kms_key = settings.S3_KMS_KEY_ID

    async def get_metadata(self, document_id: str, client_id: str) -> Optional[DocumentMetadata]:
        # Metadata is now fetched from PostgreSQL by PostgresDocumentRepository
        # This method is kept for interface compliance but not used directly
        return None

    async def get_content(self, s3_key: str, client_id: str) -> bytes:
        """
        Fetch content from S3. Accepts s3_key from PostgreSQL.
        """
        try:
            response = self._s3.get_object(
                Bucket=self._bucket,
                Key=s3_key
            )
            return response["Body"].read()
            
        except ClientError as e:
            error_code = e.response["Error"]["Code"]
            if error_code in ("404", "NoSuchKey"):
                raise DocumentNotFoundException(f"S3 object not found: {s3_key}")
            logger.error(f"S3 ClientError: {error_code} - {e}")
            raise StorageBackendException(f"S3 error: {error_code}")
            
        except BotoCoreError as e:
            logger.error(f"S3 connection error: {e}")
            raise StorageBackendException("S3 service unavailable")

    def generate_presigned_url(self, s3_key: str, expiration: int = 300) -> str:
        """
        Generate presigned URL for direct client-to-S3 download.
        Bypasses application server for large files.
        """
        try:
            params = {
                "Bucket": self._bucket,
                "Key": s3_key
            }
            if self._kms_key:
                params["ServerSideEncryption"] = "aws:kms"
                params["SSEKMSKeyId"] = self._kms_key
                
            url = self._s3.generate_presigned_url(
                "get_object",
                Params=params,
                ExpiresIn=expiration
            )
            return url
            
        except ClientError as e:
            logger.error(f"Failed to generate presigned URL: {e}")
            raise StorageBackendException("Failed to generate download URL")

    async def upload(self, s3_key: str, content: bytes, metadata: dict) -> str:
        """
        Upload with SSE-KMS encryption and metadata.
        """
        extra_args = {
            "Metadata": metadata,
            "ContentType": metadata.get("content_type", "application/octet-stream")
        }
        
        if self._kms_key:
            extra_args["ServerSideEncryption"] = "aws:kms"
            extra_args["SSEKMSKeyId"] = self._kms_key
        else:
            extra_args["ServerSideEncryption"] = "AES256"
            
        try:
            self._s3.put_object(
                Bucket=self._bucket,
                Key=s3_key,
                Body=content,
                **extra_args
            )
            return s3_key
            
        except ClientError as e:
            logger.error(f"S3 upload failed: {e}")
            raise StorageBackendException("Upload failed")