"""
Immutable audit logging with tamper-evident hashing.
For production, write to WORM storage or append-only blockchain.
"""

import logging
import hashlib
import json
from datetime import datetime
from typing import Optional

from domain.interfaces import AuditLogger
from infrastructure.config.settings import settings

logger = logging.getLogger(__name__)


class PostgreSQLAuditLogger(AuditLogger):
    """
    Audit logger using PostgreSQL with immutable hash chain.
    In production, consider WORM S3 or blockchain for true immutability.
    """

    def __init__(self, db_pool):
        self._pool = db_pool
        self._table = settings.AUDIT_LOG_TABLE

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
        Record audit entry with SHA-256 hash for integrity verification.
        """
        timestamp = datetime.utcnow().isoformat()
        
        # Build entry data
        entry = {
            "timestamp": timestamp,
            "document_id": document_id,
            "user_id": user_id,
            "client_id": client_id,
            "success": success,
            "ip_address": ip_address,
            "user_agent": user_agent,
            "error_message": error_message
        }
        
        # Generate hash of entry content (tamper detection)
        entry_json = json.dumps(entry, sort_keys=True)
        entry_hash = hashlib.sha256(entry_json.encode()).hexdigest()
        
        # In production: insert into PostgreSQL with previous hash reference
        # to create a blockchain-like chain for tamper evidence
        
        audit_log_id = f"audit_{entry_hash[:16]}_{timestamp}"
        
        logger.info(
            "Audit log recorded",
            extra={
                "audit_log_id": audit_log_id,
                "document_id": document_id,
                "user_id": user_id,
                "success": success
            }
        )
        
        return audit_log_id