"""SQLite metadata repository for local development."""

import sqlite3
import json
from datetime import datetime
from typing import Optional
from domain.models import DocumentMetadata, DocumentType, AccessLevel
from domain.interfaces import DocumentRepository
from domain.exceptions import DocumentNotFoundException, StorageBackendException
from infrastructure.config.settings import settings


class SQLiteMetadataRepository(DocumentRepository):
    """Local SQLite + filesystem storage for development."""

    def __init__(self):
        self.db_path = "accounting_metadata.db"
        self.storage_path = settings.LOCAL_STORAGE_PATH
        self._init_db()

    def _init_db(self):
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                document_id TEXT PRIMARY KEY,
                client_id TEXT NOT NULL,
                document_type TEXT NOT NULL,
                filename TEXT NOT NULL,
                content_type TEXT NOT NULL,
                size_bytes INTEGER NOT NULL,
                checksum_sha256 TEXT NOT NULL,
                created_at TEXT NOT NULL,
                access_level TEXT NOT NULL,
                owner_user_id TEXT NOT NULL
            )
        """)
        conn.commit()
        conn.close()

    async def get_metadata(self, document_id: str, client_id: str) -> Optional[DocumentMetadata]:
        conn = sqlite3.connect(self.db_path)
        cursor = conn.execute(
            "SELECT * FROM documents WHERE document_id = ? AND client_id = ?",
            (document_id, client_id)
        )
        row = cursor.fetchone()
        conn.close()
        
        if not row:
            return None
            
        return DocumentMetadata(
            document_id=row[0],
            client_id=row[1],
            document_type=DocumentType(row[2]),
            filename=row[3],
            content_type=row[4],
            size_bytes=row[5],
            checksum_sha256=row[6],
            created_at=datetime.fromisoformat(row[7]),
            access_level=AccessLevel(row[8]),
            owner_user_id=row[9]
        )

    async def get_content(self, document_id: str, client_id: str) -> bytes:
        import os
        filepath = os.path.join(self.storage_path, client_id, document_id, "document")
        if not os.path.exists(filepath):
            raise DocumentNotFoundException(f"File not found: {filepath}")
        with open(filepath, "rb") as f:
            return f.read()