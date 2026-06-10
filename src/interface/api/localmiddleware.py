"""
Production middleware with Redis-backed sliding window rate limiting.
"""

import time
import logging
from fastapi import Request, HTTPException, status
from starlette.middleware.base import BaseHTTPMiddleware

from infrastructure.cache.redis_client import get_redis

logger = logging.getLogger(__name__)


class RedisRateLimitMiddleware(BaseHTTPMiddleware):
    """
    Distributed sliding window rate limiter using Redis.
    Key pattern: rate_limit:{user_id}:{minute_bucket}
    """

    def __init__(self, app, requests_per_minute: int = 60):
        super().__init__(app)
        self._requests_per_minute = requests_per_minute

    async def dispatch(self, request: Request, call_next):
        # Skip rate limiting for health checks
        if request.url.path == "/health":
            return await call_next(request)
            
        user_id = request.headers.get("x-user-id", request.client.host)
        current_minute = int(time.time() // 60)
        key = f"rate_limit:{user_id}:{current_minute}"
        
        try:
            redis = await get_redis()
            pipe = redis.pipeline()
            pipe.incr(key)
            pipe.expire(key, 120)  # 2-minute TTL
            results = await pipe.execute()
            count = results[0]
            
            if count > self._requests_per_minute:
                logger.warning(f"Rate limit exceeded for user {user_id}")
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail=f"Rate limit exceeded: {self._requests_per_minute} requests per minute",
                    headers={"Retry-After": "60"}
                )
                
        except HTTPException:
            raise
        except Exception as e:
            # Fail open if Redis is down (don't block downloads)
            logger.error(f"Rate limiter error (fail open): {e}")
            
        return await call_next(request)