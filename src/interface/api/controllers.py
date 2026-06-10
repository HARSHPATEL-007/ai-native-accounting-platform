"""
FastAPI controllers for file download endpoints.
Handles HTTP concerns, delegates business logic to use cases.
"""

import logging
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Request, Response
from fastapi.responses import StreamingResponse

from application.use_cases.download_file import DownloadFileUseCase, DownloadFileInput
from domain.exceptions import (
    DocumentNotFoundException,
    AccessDeniedException,
    IntegrityViolationException,
    InvalidRequestException,
    StorageBackendException,
    RateLimitExceededException
)
from interface.api.dependencies import get_download_use_case, get_current_user

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/downloads", tags=["downloads"])


@router.get("/{document_id}")
async def download_document(
    document_id: str,
    request: Request,
    response: Response,
    document_type: Optional[str] = None,
    use_case: DownloadFileUseCase = Depends(get_download_use_case),
    current_user: dict = Depends(get_current_user)
):
    """
    Securely download a financial document by ID.
    
    Args:
        document_id: Unique document identifier (UUID)
        document_type: Optional document type filter for validation
        current_user: Authenticated user context from JWT
        
    Returns:
        StreamingResponse with document content and appropriate headers
        
    Raises:
        404: Document not found
        403: Access denied
        400: Invalid request
        409: Integrity violation (tampering detected)
        500: Storage backend error
    """
    try:
        # Build use case input
        input_data = DownloadFileInput(
            document_id=document_id,
            requesting_user_id=current_user["user_id"],
            requesting_client_id=current_user["client_id"],
            user_access_level=current_user["access_level"],
            ip_address=current_user["ip_address"],
            user_agent=current_user["user_agent"],
            document_type=document_type
        )
        
        # Execute use case
        result = await use_case.execute(input_data)
        
        # Set security headers
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Content-Security-Policy"] = "default-src 'none'"
        response.headers["X-Audit-Log-ID"] = result.audit_log_id
        
        # Sanitize filename for Content-Disposition
        safe_filename = result.metadata.filename.replace('"', '\\"')
        
        # Return streaming response for memory efficiency with large files
        return StreamingResponse(
            iter([result.content]),
            media_type=result.metadata.content_type,
            headers={
                "Content-Disposition": f'attachment; filename="{safe_filename}"',
                "Content-Length": str(result.metadata.size_bytes),
                "X-Document-Checksum": result.metadata.checksum_sha256,
                "X-Document-Type": result.metadata.document_type.value,
                "Cache-Control": "no-store, no-cache, must-revalidate, proxy-revalidate",
                "Pragma": "no-cache",
                "Expires": "0"
            }
        )
        
    except InvalidRequestException as e:
        logger.warning(f"Invalid download request: {e}", extra={"document_id": document_id})
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
        
    except DocumentNotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
        
    except AccessDeniedException as e:
        logger.warning(
            "Access denied",
            extra={
                "document_id": document_id,
                "user_id": current_user.get("user_id"),
                "client_id": current_user.get("client_id")
            }
        )
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
        
    except IntegrityViolationException as e:
        logger.error(
            f"Integrity violation for document {document_id}: {e}",
            extra={"user_id": current_user.get("user_id")}
        )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Document integrity check failed. Contact support immediately."
        )
        
    except StorageBackendException as e:
        logger.error(f"Storage backend error: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Document storage temporarily unavailable"
        )
        
    except RateLimitExceededException as e:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Please try again later."
        )
        
    except Exception as e:
        logger.exception(f"Unhandled error downloading {document_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )