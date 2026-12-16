
import math
import time

from collections import deque
from threading import Lock

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse


class RateLimiter:

    def __init__(self, window=60):

        self.window = window
        self.requests = {}
        self.lock = Lock()
        self.last_cleanup = time.monotonic()

    def check(self, key, limit):

        with self.lock:

            now = time.monotonic()
            cutoff = now - self.window

            # Remove expired client entries
            if now - self.last_cleanup >= self.window:

                expired = [
                    client_key
                    for client_key, timestamps
                    in self.requests.items()
                    if not timestamps
                    or timestamps[-1] <= cutoff
                ]

                for client_key in expired:

                    del self.requests[client_key]

                self.last_cleanup = now

            timestamps = self.requests.setdefault(
                key, deque()
            )

            # Remove requests outside the window
            while timestamps and timestamps[0] <= cutoff:

                timestamps.popleft()

            # Reject requests above the limit
            if len(timestamps) >= limit:

                retry_after = max(
                    1,
                    math.ceil(
                        timestamps[0]
                        + self.window
                        - now
                    )
                )

                return False, retry_after

            timestamps.append(now)

            return True, 0


class RateLimitMiddleware(BaseHTTPMiddleware):

    def __init__(self, app):

        super().__init__(app)

        self.limiter = RateLimiter(window=60)

    async def dispatch(
        self,
        request,
        call_next
    ):

        path = request.url.path

        # Exclude health checks and preflight requests
        if (
            path == "/health"
            or request.method == "OPTIONS"
        ):

            return await call_next(request)

        client_ip = (
            request.client.host
            if request.client
            else "unknown"
        )

        # Endpoint-specific limits
        if path.rstrip("/") == "/assistant":

            category = "assistant"
            limit = 5

        elif path.rstrip("/") == "/incidents/map":

            category = "map"
            limit = 30

        else:

            category = "general"
            limit = 120

        key = (client_ip, category)

        allowed, retry_after = self.limiter.check(
            key,
            limit
        )

        if not allowed:

            return JSONResponse(
                status_code=429,
                content={
                    "detail": "Too many requests",
                    "retry_after": retry_after
                },
                headers={
                    "Retry-After": str(retry_after)
                }
            )

        return await call_next(request)
