"""Sliding-window in-memory rate limiter for sensitive auth and AI endpoints."""

from collections import defaultdict, deque
import time

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse


class SlidingWindowRateLimiter:
    """Thread-safe/async-safe per-client sliding-window request limiter."""

    def __init__(self) -> None:
        self._buckets: dict[str, deque[float]] = defaultdict(deque)
        self.enabled: bool = True

    def reset(self) -> None:
        self._buckets.clear()

    def is_allowed(self, key: str, max_requests: int, window_seconds: int) -> tuple[bool, int]:
        if not self.enabled:
            return True, 0
        now = time.monotonic()
        cutoff = now - window_seconds
        q = self._buckets[key]
        while q and q[0] <= cutoff:
            q.popleft()
        if len(q) >= max_requests:
            retry_after = max(1, int(window_seconds - (now - q[0])))
            return False, retry_after
        q.append(now)
        return True, 0


rate_limiter = SlidingWindowRateLimiter()

RATE_POLICIES: dict[str, tuple[int, int]] = {
    "/api/v1/auth/login": (20, 60),
    "/api/v1/auth/bootstrap": (10, 60),
    "/api/v1/ai-workspace/query": (30, 60),
    "/api/v1/llm/analyze-packet": (30, 60),
}


class RateLimitAndSecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Apply rate limits on sensitive endpoints and attach HTTP security headers."""

    async def dispatch(self, request: Request, call_next) -> Response:
        path = request.url.path
        policy = RATE_POLICIES.get(path)
        if policy is not None and request.method == "POST":
            client_ip = request.client.host if request.client else "unknown"
            key = f"{client_ip}:{path}"
            allowed, retry_after = rate_limiter.is_allowed(key, policy[0], policy[1])
            if not allowed:
                return JSONResponse(
                    status_code=429,
                    content={"detail": "Rate limit exceeded. Please retry shortly."},
                    headers={"Retry-After": str(retry_after)},
                )

        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        if path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response
