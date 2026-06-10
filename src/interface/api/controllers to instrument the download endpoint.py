# Add to imports
from main import (
    download_requests, download_duration, download_size,
    integrity_violations, access_denied, rate_limit_hits,
    storage_errors, auth_failures, active_downloads
)
import time

# Inside download_document function, wrap the core logic:
@router.get("/{document_id}")
async def download_document(
    document_id: str,
    request: Request,
    response: Response,
    document_type: Optional[str] = None,
    use_case: DownloadFileUseCase = Depends(get_download_use_case),
    current_user: dict = Depends(get_current_user)
):
    start_time = time.time()
    active_downloads.inc()
    
    try:
        # ... existing validation logic ...
        
        result = await use_case.execute(input_data)
        
        # Record success metrics
        duration = time.time() - start_time
        download_requests.labels(
            status="200",
            document_type=result.metadata.document_type.value,
            client_id=current_user["client_id"]
        ).inc()
        download_duration.observe(duration)
        download_size.observe(result.metadata.size_bytes)
        
        return StreamingResponse(...)
        
    except AccessDeniedException:
        access_denied.labels(reason="rbac").inc()
        raise HTTPException(status_code=403, detail="Access denied")
        
    except IntegrityViolationException:
        integrity_violations.inc()
        raise HTTPException(status_code=409, detail="Integrity violation")
        
    except StorageBackendException as e:
        storage_errors.labels(backend="s3").inc()
        raise HTTPException(status_code=503, detail="Storage unavailable")
        
    finally:
        active_downloads.dec()