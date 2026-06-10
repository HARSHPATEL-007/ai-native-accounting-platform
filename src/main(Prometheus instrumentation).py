-"""
Production FastAPI with Prometheus metrics.
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST
from starlette.responses import Response

from interface.api.controllers import router as download_router
from interface.api.middleware import (
    SecurityHeadersMiddleware,
    RequestLoggingMiddleware,
    RedisRateLimitMiddleware
)
from infrastructure.db.connection import init_pool, close_pool
from infrastructure.cache.redis_client import close_redis
from infrastructure.config.settings import settings

import logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s"
)
logger = logging.getLogger(__name__)

# Prometheus metrics
download_requests = Counter(
    'download_requests_total',
    'Total download requests',
    ['status', 'document_type', 'client_id']
)

download_duration = Histogram(
    'download_request_duration_seconds',
    'Download request latency',
    buckets=[0.1, 0.25, 0.5, 1.0, 2.0, 5.0, 10.0]
)

download_size = Histogram(
    'download_file_size_bytes',
    'Downloaded file sizes',
    buckets=[1024, 10240, 102400, 1048576, 10485760, 104857600]
)

integrity_violations = Counter(
    'download_integrity_violations_total',
    'Document integrity check failures'
)

access_denied = Counter(
    'download_access_denied_total',
    'Access denied attempts',
    ['reason']
)

rate_limit_hits = Counter(
    'download_rate_limit_hits_total',
    'Rate limited requests'
)

storage_errors = Counter(
    'download_storage_errors_total',
    'Storage backend errors',
    ['backend']
)

auth_failures = Counter(
    'download_auth_failures_total',
    'Authentication failures',
    ['reason']
)

active_downloads = Gauge(
    'download_active_requests',
    'Currently active download requests'
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"Starting {settings.APP_NAME}")
    await init_pool()
    from infrastructure.cache.redis_client import get_redis
    await get_redis()
    yield
    logger.info("Shutting down...")
    await close_pool()
    await close_redis()


app = FastAPI(
    title="File Download Service",
    description="Secure document download for AI-Native Accounting Platform",
    version="1.0.0",
    lifespan=lifespan,
    docs_url=None,
    redoc_url=None,
    openapi_url=None
)

app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RedisRateLimitMiddleware, requests_per_minute=settings.RATE_LIMIT_REQUESTS_PER_MINUTE)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://app.accounting-platform.com"],
    allow_credentials=True,
    allow_methods=["GET"],
    allow_headers=["Authorization", "Content-Type"],
    expose_headers=["X-Audit-Log-ID", "X-Document-Checksum", "X-Correlation-ID"]
)

app.include_router(download_router)

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": settings.APP_NAME}

@app.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint."""
    return Response(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST
    )