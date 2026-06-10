"""
Use case layer for specific download scenarios.
Provides specialized entry points for different document types.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional
from domain.models import DownloadRequest, AccessLevel, DocumentType
from domain.exceptions import InvalidRequestException
from application.services.download_service import DownloadService


@dataclass(frozen=True)
class DownloadFileInput:
    """Input DTO for download file use case."""
    document_id: str
    requesting_user_id: str
    requesting_client_id: str
    user_access_level: str
    ip_address: str
    user_agent: Optional[str] = None
    document_type: Optional[str] = None  # Optional filter for extra validation


class DownloadFileUseCase:
    """
    Primary use case for downloading financial documents.
    Handles input validation and delegates to domain service.
    """

    def __init__(self, download_service: DownloadService):
        self._service = download_service

    async def execute(self, input_data: DownloadFileInput):
        """
        Execute download with additional use-case specific validation.
        
        Args:
            input_data: Validated input parameters
            
        Returns:
            DownloadResult from domain service
            
        Raises:
            InvalidRequestException: If input validation fails
        """
        # Validate access level enum
        try:
            access_level = AccessLevel(input_data.user_access_level)
        except ValueError:
            raise InvalidRequestException(f"Invalid access level: {input_data.user_access_level}")

        # Validate document type if provided
        if input_data.document_type:
            try:
                DocumentType(input_data.document_type)
            except ValueError:
                raise InvalidRequestException(f"Invalid document type: {input_data.document_type}")

        # Construct domain request
        request = DownloadRequest(
            document_id=input_data.document_id,
            requesting_user_id=input_data.requesting_user_id,
            requesting_client_id=input_data.requesting_client_id,
            user_access_level=access_level,
            requested_at=datetime.utcnow(),
            ip_address=input_data.ip_address,
            user_agent=input_data.user_agent
        )

        return await self._service.execute(request)