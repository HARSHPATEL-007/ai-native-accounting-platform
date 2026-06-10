"""
Tests for RBAC authorization logic.
"""

import pytest
from infrastructure.security.auth_validator import RBACAuthValidator


class TestRBACAuthValidator:
    """Test suite for multi-tenant RBAC."""

    @pytest.fixture
    def validator(self):
        return RBACAuthValidator()

    def test_same_tenant_access(self, validator):
        """Test access within same tenant."""
        assert validator.validate_access(
            user_access_level="read_own",
            required_access_level="read_own",
            user_client_id="client-a",
            document_client_id="client-a",
            owner_user_id="user-1",
            requesting_user_id="user-1"
        ) is True

    def test_cross_tenant_blocked(self, validator):
        """Test strict tenant isolation."""
        assert validator.validate_access(
            user_access_level="admin",
            required_access_level="read_own",
            user_client_id="client-a",
            document_client_id="client-b",
            owner_user_id="user-1",
            requesting_user_id="user-1"
        ) is False

    def test_hierarchy_insufficient(self, validator):
        """Test level hierarchy enforcement."""
        assert validator.validate_access(
            user_access_level="read_own",
            required_access_level="admin",
            user_client_id="client-a",
            document_client_id="client-a",
            owner_user_id="user-1",
            requesting_user_id="user-1"
        ) is False

    def test_admin_override(self, validator):
        """Test admin can access everything."""
        assert validator.validate_access(
            user_access_level="admin",
            required_access_level="read_firm",
            user_client_id="client-a",
            document_client_id="client-a",
            owner_user_id="user-1",
            requesting_user_id="user-2"
        ) is True

    def test_read_own_others_blocked(self, validator):
        """Test READ_OWN only for own documents."""
        assert validator.validate_access(
            user_access_level="read_own",
            required_access_level="read_own",
            user_client_id="client-a",
            document_client_id="client-a",
            owner_user_id="user-1",
            requesting_user_id="user-2"
        ) is False

    def test_read_client_access_others(self, validator):
        """Test READ_CLIENT can access any document in tenant."""
        assert validator.validate_access(
            user_access_level="read_client",
            required_access_level="read_own",
            user_client_id="client-a",
            document_client_id="client-a",
            owner_user_id="user-1",
            requesting_user_id="user-2"
        ) is True