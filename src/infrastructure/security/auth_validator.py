"""
RBAC implementation with multi-tenant isolation.
"""

import logging
from typing import Optional

from domain.interfaces import AuthValidator

logger = logging.getLogger(__name__)


class RBACAuthValidator(AuthValidator):
    """
    Role-Based Access Control with tenant isolation.
    
    Access hierarchy (most to least permissive):
        ADMIN > READ_FIRM > READ_CLIENT > READ_OWN
    """

    _HIERARCHY = {
        "admin": 4,
        "read_firm": 3,
        "read_client": 2,
        "read_own": 1
    }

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
        Evaluate access request against RBAC rules.
        
        Rules:
            1. Cross-tenant access is NEVER allowed (strict isolation)
            2. User must have sufficient hierarchy level
            3. READ_OWN only permits access to user's own documents
        """
        # Rule 1: Strict tenant isolation
        if user_client_id != document_client_id:
            logger.warning(
                "Cross-tenant access blocked",
                extra={
                    "user_client": user_client_id,
                    "document_client": document_client_id,
                    "user_id": requesting_user_id
                }
            )
            return False

        # Rule 2: Hierarchy check
        user_level = self._HIERARCHY.get(user_access_level, 0)
        required_level = self._HIERARCHY.get(required_access_level, 0)
        
        if user_level < required_level:
            return False

        # Rule 3: READ_OWN restriction
        if required_access_level == "read_own" and requesting_user_id != owner_user_id:
            return False

        return True