"""
Tests for path traversal and filename sanitization.
"""

import pytest
from infrastructure.security.path_sanitizer import PathSanitizer


class TestPathSanitizer:
    """Security-focused tests for input sanitization."""

    def test_sanitize_valid_filename(self):
        """Test normal filename passes."""
        assert PathSanitizer.sanitize_filename("report.pdf") == "report.pdf"

    def test_sanitize_with_spaces(self):
        """Test spaces are preserved."""
        assert PathSanitizer.sanitize_filename("CMA Report 2024.pdf") == "CMA Report 2024.pdf"

    def test_sanitize_null_byte(self):
        """Test null byte injection blocked."""
        with pytest.raises(ValueError, match="invalid"):
            PathSanitizer.sanitize_filename("file\x00.txt")

    def test_sanitize_path_traversal(self):
        """Test directory traversal blocked."""
        result = PathSanitizer.sanitize_filename("../../../etc/passwd")
        assert ".." not in result
        assert "/" not in result

    def test_sanitize_long_filename(self):
        """Test length limit enforced."""
        with pytest.raises(ValueError, match="exceeds"):
            PathSanitizer.sanitize_filename("a" * 300)

    def test_is_safe_path_component(self):
        """Test path component validation."""
        assert PathSanitizer.is_safe_path_component("valid-name") is True
        assert PathSanitizer.is_safe_path_component("../../../etc") is False
        assert PathSanitizer.is_safe_path_component("") is False

    def test_sanitize_shell_metacharacters(self):
        """Test shell metacharacters removed."""
        result = PathSanitizer.sanitize_filename("file; rm -rf /.txt")
        assert ";" not in result
        assert "`" not in result
        assert "$" not in result