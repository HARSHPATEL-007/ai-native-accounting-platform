"""
Path and filename sanitization utilities.
Prevents path traversal, null byte injection, and malicious filenames.
"""

import re
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

# Allowed characters: alphanumeric, spaces, hyphens, underscores, dots
# No path separators, control characters, or shell metacharacters
SAFE_FILENAME_PATTERN = re.compile(r'^[\w\s\-\.]+$')
MAX_FILENAME_LENGTH = 255


class PathSanitizer:
    """
    Input sanitization for file-related operations.
    Defense against path traversal, null bytes, and malicious filenames.
    """

    @staticmethod
    def sanitize_filename(filename: str) -> str:
        """
        Sanitize user-provided filename for safe storage.
        
        Args:
            filename: Raw filename input
            
        Returns:
            Sanitized filename safe for filesystem use
            
        Raises:
            ValueError: If filename contains dangerous characters or patterns
        """
        if not filename:
            raise ValueError("Filename cannot be empty")
        
        # Check for null bytes
        if '\x00' in filename:
            logger.warning("Null byte detected in filename - possible injection attempt")
            raise ValueError("Filename contains invalid characters")
        
        # Normalize path separators to prevent traversal
        normalized = filename.replace('\\', '/')
        basename = Path(normalized).name
        
        # Check length
        if len(basename) > MAX_FILENAME_LENGTH:
            raise ValueError(f"Filename exceeds maximum length of {MAX_FILENAME_LENGTH}")
        
        # Validate against safe pattern
        if not SAFE_FILENAME_PATTERN.match(basename):
            # Remove or replace unsafe characters
            safe = re.sub(r'[^\w\s\-\.]', '_', basename)
            logger.info(f"Filename sanitized: '{filename}' -> '{safe}'")
            return safe
        
        return basename

    @staticmethod
    def is_safe_path_component(component: str) -> bool:
        """
        Check if a path component is safe (no traversal patterns).
        
        Returns:
            bool: True if safe, False otherwise
        """
        if not component:
            return False
        
        dangerous_patterns = ['..', '/', '\\', '\x00', '~']
        return not any(pattern in component for pattern in dangerous_patterns)