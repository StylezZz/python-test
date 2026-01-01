"""
Rate limiting module for the Financial Risk Entities API
Implements a sliding window rate limiter: 20 requests per minute per API key
"""
from fastapi import HTTPException, status, Request
from datetime import datetime, timedelta
from collections import defaultdict
from typing import Dict, List
import asyncio


class RateLimiter:
    """
    Token bucket rate limiter implementation
    Limits requests to a specified number per time window
    """

    def __init__(self, max_requests: int = 20, time_window: int = 60):
        """
        Initialize the rate limiter
        Args:
            max_requests: Maximum number of requests allowed per time window
            time_window: Time window in seconds (default: 60 seconds = 1 minute)
        """
        self.max_requests = max_requests
        self.time_window = time_window
        # Store request timestamps per API key
        self.requests: Dict[str, List[datetime]] = defaultdict(list)
        # Lock for thread safety
        self._lock = asyncio.Lock()

    async def check_rate_limit(self, api_key: str) -> bool:
        """
        Check if the request should be allowed based on rate limit
        Args:
            api_key: The API key making the request
        Returns:
            bool: True if request is allowed, raises HTTPException if rate limit exceeded
        Raises:
            HTTPException: If rate limit is exceeded
        """
        async with self._lock:
            current_time = datetime.now()
            cutoff_time = current_time - timedelta(seconds=self.time_window)

            # Get request history for this API key
            request_history = self.requests[api_key]

            # Remove old requests outside the time window
            request_history[:] = [
                timestamp for timestamp in request_history
                if timestamp > cutoff_time
            ]

            # Check if rate limit is exceeded
            if len(request_history) >= self.max_requests:
                # Calculate when the rate limit will reset
                oldest_request = min(request_history)
                reset_time = oldest_request + timedelta(seconds=self.time_window)
                wait_seconds = (reset_time - current_time).total_seconds()

                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail={
                        "error": "Rate limit exceeded",
                        "message": f"Maximum {self.max_requests} requests per {self.time_window} seconds allowed",
                        "retry_after": int(wait_seconds) + 1,
                        "current_usage": len(request_history),
                        "limit": self.max_requests
                    },
                    headers={
                        "X-RateLimit-Limit": str(self.max_requests),
                        "X-RateLimit-Remaining": "0",
                        "X-RateLimit-Reset": str(int(reset_time.timestamp())),
                        "Retry-After": str(int(wait_seconds) + 1)
                    }
                )

            # Add current request to history
            request_history.append(current_time)
            self.requests[api_key] = request_history

            return True

    def get_rate_limit_info(self, api_key: str) -> dict:
        """
        Get current rate limit status for an API key
        Args:
            api_key: The API key to check
        Returns:
            dict: Rate limit information
        """
        current_time = datetime.now()
        cutoff_time = current_time - timedelta(seconds=self.time_window)

        # Get request history
        request_history = self.requests.get(api_key, [])

        # Count requests in current window
        active_requests = [
            timestamp for timestamp in request_history
            if timestamp > cutoff_time
        ]

        remaining = max(0, self.max_requests - len(active_requests))

        # Calculate reset time
        if active_requests:
            oldest_request = min(active_requests)
            reset_time = oldest_request + timedelta(seconds=self.time_window)
        else:
            reset_time = current_time + timedelta(seconds=self.time_window)

        return {
            "limit": self.max_requests,
            "remaining": remaining,
            "reset": int(reset_time.timestamp()),
            "used": len(active_requests),
            "window_seconds": self.time_window
        }

    async def clear_api_key(self, api_key: str):
        """
        Clear rate limit history for an API key
        Args:
            api_key: The API key to clear
        """
        async with self._lock:
            if api_key in self.requests:
                del self.requests[api_key]

    async def clear_all(self):
        """Clear all rate limit history"""
        async with self._lock:
            self.requests.clear()


# Global rate limiter instance
# 20 requests per minute per API key
rate_limiter = RateLimiter(max_requests=20, time_window=60)


async def check_rate_limit(request: Request, api_key: str) -> None:
    """
    Middleware function to check rate limits
    Args:
        request: FastAPI request object
        api_key: The API key from authentication
    Raises:
        HTTPException: If rate limit exceeded
    """
    await rate_limiter.check_rate_limit(api_key)

    # Add rate limit headers to response
    rate_info = rate_limiter.get_rate_limit_info(api_key)

    # Store in request state for later use in response
    request.state.rate_limit = rate_info
