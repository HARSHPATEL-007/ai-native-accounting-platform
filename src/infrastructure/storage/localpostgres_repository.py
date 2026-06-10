"""
Production PostgreSQL document repository with RLS.
"""

import logging
from typing import Optional
import asyncpg

from domain.models import DocumentMetadata, DocumentType, AccessLevel
from domain.interfaces import DocumentRepository
from domain.exceptions import DocumentNotFoundException, StorageBackendException
from infrastructure.db.connection import get_connection, execute_with_rls

logger = logging.getLogger(__name__)


class PostgresDocumentRepository(DocumentRepository):
    """
    PostgreSQL-backed metadata repository with Row-Level Security.
    Actual file content is still fetched from S3 via s3_key column.
    """

    def __init__(self, s3_repository: DocumentRepository):
        self._s3 = s3_repository

    async def get_metadata(self, document_id: str, client_id: str) -> Optional[DocumentMetadata]:
        async with get_connection() as conn:
            await execute_with_rls(conn, client_id)
            
            row = await conn.fetchrow(
                """
                SELECT document_id, client_id, document_type, filename,
                       content_type, size_bytes, checksum_sha256, created_at,
                       access_level, owner_user_id
                FROM documents
                WHERE document_id = $1
                """,
                document_id
            )
            
            if not row:
                return None
                
            return DocumentMetadata(
                document_id=row["document_id"],
                client_id=row["client_id"],
                document_type=DocumentType(row["document_type"]),
                filename=row["filename"],
                content_type=row["content_type"],
                size_bytes=row["size_bytes"],
                checksum_sha256=row["checksum_sha256"],
                created_at=row["created_at"],
                access_level=AccessLevel(row["access_level"]),
                owner_user_id=row["owner_user_id"]
            )

    async def get_content(self, document_id: str, client_id: str) -> bytes:
        # Fetch metadata first to get S3 key
        async with get_connection() as conn:
            await execute_with_rls(conn, client_id)
            
            row = await conn.fetchrow(
                "SELECT s3_key FROM documents WHERE document_id = $1",
                document_id
            )
            
            if not row:
                raise DocumentNotFoundException(f"Document {document_id} not found")
            
            s3_key = row["s3_key"]
            
        # Delegate to S3 for actual content
        return await self._s3.get_content(s3_key, client_id)