"""
Production FastAPI entry point with graceful startup/shutdown.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from interface.api.controllers import router as download_router
from interface.api.middleware import (
    SecurityHeadersMiddleware,
    RequestLoggingMiddleware,
    RedisRateLimitMiddleware
)
from infrastructure.db.connection import init_pool, close_pool
from infrastructure.cache.redis_client import close_redis
from infrastructure.config.settings import settings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage external connection lifecycles."""
    logger.info(f"Starting {settings.APP_NAME}")
    
    # Initialize PostgreSQL pool
    await init_pool()
    
    # Test Redis connection
    from infrastructure.cache.redis_client import get_redis
    await get_redis()
    
    yield
    
    # Cleanup
    logger.info("Shutting down...")
    await close_pool()
    await close_redis()


app = FastAPI(
    title="File Download Service",
    description="Secure document download for AI-Native Accounting Platform",
    version="1.0.0",
    lifespan=lifespan,
    docs_url=None,  # Disable docs in production
    redoc_url=None,
    openapi_url=None
)

# Security middleware
app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RedisRateLimitMiddleware, requests_per_minute=settings.RATE_LIMIT_REQUESTS_PER_MINUTE)

# CORS (strict in production)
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